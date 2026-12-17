#!/usr/bin/env python3
""""What it does" for Oklahoma's light history (2015-2022, states/ok/light.py): each bill's long title ("An Act relating
to schools; creating the ...; requiring ...; and providing an effective date."), read from its text through LegiScan
(the owner's fallback, 2026-11-29: December's queries, which the month doesn't need, and none in January).

Why LegiScan: the Legislature's own copies are on www.oklegislature.gov (and its file server webserver1.lsb.state.ok.us),
whose robots.txt is "User-agent: * / Disallow: /" and names ClaudeBot again (read 2026-11-29); okhouse.gov's legislation
pages only link there, and oksenate.gov answers with a script challenge. The light files (from LegiScan's datasets) keep
only the short catch title ("Schools; Education Reform Act of 2026"), and the datasets' zips weren't kept, so each bill
costs two queries: getBill (its texts' doc_ids) and getBillText (the PDF, base64), plus one getMasterList per LegiScan
session for the bill ids (8 in all). Never a dataset again.

- Which: every light record but shell bills and narrow ones, in order: laws and vetoes, then bills that passed a house,
  then ones a committee reported, then the rest; newest Legislature first within each. The text: for a law, its latest
  version (the enrolled act's title says what became law); otherwise the bill as introduced.
- Text: from "An Act" (or "A Joint Resolution") to "BE IT ENACTED" / "BE IT RESOLVED", line numbers and page footers
  out; statute citations ("amending 70 O.S. 2021, Section 11-103.6, as amended by ...") and stock items ("providing an
  effective date", "declaring an emergency", "providing for codification") dropped, so the 600 characters a light record
  keeps go to what the bill does.
- legiscan.py's `read_old_texts()` makes the queries: only in OLD_TEXT_MONTH (December 2026), after the bills and the
  supplements, within the day's paced allowance and counted in it, never past OLD_TEXT_TOTAL queries in all; it stops on
  its own by the month's end, so January's budget is untouched.
- Each answer is kept for good in data/ok/light_texts.json (the download job's cache): {"ids": {session_id: {number:
  bill_id}}, "bills": {"2019:HB1464": {"id", "doc", "mime", "head": the text up to the enacting clause, "text"}}}. `python3 states/light.py --what ok` then adds the
  titles to the light files with no queries (states/ok/light.py's what()), after copy-data.yml brings the file over.

Usage: python3 states/ok/light_texts.py   (what's read and what's left, a few titles; no queries)
"""
import base64, glob, gzip, json, os, re, subprocess, sys, tempfile

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

DATA = os.path.join(HERE, "data", "ok")
PATH = os.path.join(DATA, "light_texts.json")
LISTS = os.path.join(HERE, "data", "legiscan", "datasetlist_ok.json")


def read():
    try:
        return json.load(open(PATH))
    except (OSError, ValueError):
        return {}


def save(cache):
    os.makedirs(DATA, exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cache, f, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    os.replace(tmp, PATH)


def records():
    """[(session, record)] of the light files written (data/ok/light_<session>.json.gz)."""
    out = []
    for p in sorted(glob.glob(os.path.join(DATA, "light_*.json.gz"))):
        m = re.search(r"light_(\d{4})\.json\.gz$", p)
        if m:
            with gzip.open(p, "rt", encoding="utf-8") as f:
                out += [(int(m.group(1)), r) for r in json.load(f).get("bills") or []]
    return out


def tier(r):
    s = r.get("stage") or 0
    return 0 if s >= 5 else 1 if s >= 2 else 2 if s >= 1 else 3


def sessions_of(session):
    """LegiScan's regular session ids for a Legislature (named by its odd year), the even year's first: it holds the
    whole Legislature (convert.py's session_folders())."""
    try:
        lists = json.load(open(LISTS))["datasetlist"]
    except (OSError, ValueError, KeyError):
        return []
    by_year = {int(d["year_start"]): int(d["session_id"]) for d in lists if not int(d.get("special") or 0)}
    return [by_year[y] for y in (session + 1, session) if y in by_year]


def wanted(cache):
    """[(op, id, key, session_id)] in order: the master lists still missing (getMasterList, its session_id), then for
    each record: getBill (bill_id) when its texts aren't known, else getBillText (doc_id) when its text isn't read."""
    ids = cache.get("ids") or {}
    bills = cache.get("bills") or {}
    rows, lists = [], []
    recs = [(s, r) for s, r in records() if not r.get("shell") and not r.get("narrow") and r.get("nums")]
    for s in sorted({s for s, _ in recs}, reverse=True):
        for sid in sessions_of(s):
            if str(sid) not in ids:
                lists.append(("getMasterList", sid, None, sid))
    if lists:
        return lists
    recs.sort(key=lambda x: (tier(x[1]), -x[0], x[1]["nums"][0]))
    for s, r in recs:
        num = r["nums"][0]
        key = f"{s}:{num}"
        x = bills.get(key)
        if x is None:
            bid = next((ids[str(sid)][num] for sid in sessions_of(s) if num in (ids.get(str(sid)) or {})), None)
            if bid:
                rows.append(("getBill", bid, key, None))
        elif x.get("doc") and "text" not in x:
            rows.append(("getBillText", x["doc"], key, None))
    return rows


def plan(cache):
    """{tier name: queries left} for the log."""
    names = ("laws and vetoes", "passed a house", "reported", "in committee")
    tiers = {f"{s}:{r['nums'][0]}": tier(r) for s, r in records() if r.get("nums")}
    out = {}
    for op, _, key, _ in wanted(cache):
        name = "master lists" if op == "getMasterList" else names[tiers.get(key, 3)]
        out[name] = out.get(name, 0) + (2 if op == "getBill" else 1)
    return out


def stage_of(key):
    for s, r in records():
        if f"{s}:{r['nums'][0]}" == key:
            return r.get("stage") or 0
    return 0


def take(cache, op, ident, key, answer, stages=None):
    """Keep what a query answered."""
    if op == "getMasterList":
        out = {}
        for k, e in (answer.get("masterlist") or {}).items():
            if isinstance(e, dict) and e.get("bill_id") and e.get("number"):
                out[re.sub(r"\s+", "", e["number"])] = int(e["bill_id"])
        cache.setdefault("ids", {})[str(ident)] = out
        return
    bills = cache.setdefault("bills", {})
    if op == "getBill":
        texts = sorted((answer.get("bill") or {}).get("texts") or [], key=lambda t: (t.get("date") or "", t.get("doc_id") or 0))
        law = (stages or {}).get(key, 0) >= 5
        t = (texts[-1] if law else texts[0]) if texts else None
        bills[key] = {"id": ident, "doc": t.get("doc_id") if t else None, "mime": (t or {}).get("mime") or ""}
        if not t:
            bills[key]["text"] = ""
        return
    doc = answer.get("text") or {}
    try:
        raw = base64.b64decode(doc.get("doc") or "")
    except ValueError:
        raw = b""
    mime = doc.get("mime") or bills.get(key, {}).get("mime") or ""
    text = plain(raw, mime)
    # (The text's opening is kept too, up to the enacting clause, so a better long_title() can read it again with no
    # query.)
    cut = re.search(r"BE IT (?:ENACTED|RESOLVED)", text)
    x = bills.setdefault(key, {})
    x["head"] = text[:min(cut.end() if cut else 3000, 6000)]
    x["text"] = long_title(text)


def plain(raw, mime):
    if not raw:
        return ""
    if "pdf" in mime or raw[:5] == b"%PDF-":
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(raw)
            f.flush()
            try:
                return subprocess.run(["pdftotext", "-enc", "UTF-8", f.name, "-"], capture_output=True, text=True,
                                      timeout=60).stdout
            except (OSError, subprocess.SubprocessError):
                return ""
    if "html" in mime or b"<html" in raw[:2000].lower():
        t = raw.decode("utf-8", "replace")
        t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
        t = re.sub(r"(?i)<br\s*/?>|</p>|</div>", "\n", t)
        import html
        return html.unescape(re.sub(r"<[^>]+>", " ", t))
    return ""


# Statute citations inside a long title: "70 O.S. 2021, Section 11-103.6", "Sections 1, 2 and 3", "as last amended by
# Section 1, Chapter 323, O.S.L. 2022", "(70 O.S. Supp. 2022, Section 11-103.6)", "Section 2 of this act".
CITE = re.compile(r"\(\s*\d+\s+O\.\s?S\.[^)]*\)|"
                  r",?\s*as (?:last )?(?:amended|renumbered) by [^;]*?O\.\s?S\.\s?L\.\s+\d{4}(?:,\s*Sections?\s+\d[\w.\-]*(?:\s*(?:,|and)\s*\d[\w.\-]*)*)?|"
                  r"\b\d+\s+O\.\s?S\.\s+(?:Supp\.\s+)?\d{4},?\s+Sections?\s+\d[\w.\-]*(?:\s*(?:,|and|through)\s*(?:Sections?\s+)?\d[\w.\-]*)*|"
                  r",?\s*Sections?\s+\d[\w.\-]*(?:\s*(?:,|and|through)\s*\d[\w.\-]*)*\s+of this act", re.I)
STOCK = re.compile(r"^(?:and\s+)?(?:providing (?:an?|for an?) (?:effective|operative) dates?|providing effective dates?|"
                   r"declaring an emergency|providing for (?:non|re)?codification|providing for noncodification|"
                   r"providing (?:a )?short titles?|providing for severability|providing severability|"
                   r"updating (?:statutory )?(?:language|references|citations)|making language gender neutral|"
                   r"repealing duplicate sections?|amending\s*|repealing\s*|which relates? to\s*)\.?$", re.I)


def long_title(text):
    """The bill's long title, tidied (see the module's note); "" when the text has none."""
    lines = []
    for line in (text or "").replace("\f", "\n").splitlines():
        s = line.strip()
        if not s or re.fullmatch(r"\d{1,2}", s) or re.search(r"\bPage \d+(?: of \d+)?\s*$", s) \
                or re.match(r"Req\. No\.", s) or re.fullmatch(r"(?:ENR|ENGR)\.\s*[HS]\.\s*[BJ]\.\s*NO\.\s*\d+", s):
            continue
        lines.append(re.sub(r"^\d{1,2}\s+", "", s))
    body = " ".join(lines)
    body = re.sub(r"(\w)- (\w)", lambda m: m.group(1) + ("-" if m.group(2)[0].isupper() else "") + m.group(2), body)
    body = re.sub(r"\s+", " ", body)
    # (The last "An Act relating to ..." before the enacting clause: an enrolled text opens with a bare "An Act" and
    # the heading, "ENROLLED HOUSE BILL NO. 1003 By: Sanders ... of the Senate", and an amendment repeats the title
    # it replaces. A text kept only to its first 3,000 characters, with no enacting clause, is read to its last
    # complete item. The samples of 2026-12-17, 1,378 bills.)
    end = re.search(r"\bBE IT (?:ENACTED|RESOLVED)\b", body)
    starts = list(re.finditer(r"\b(?:An Act|AN ACT|A Joint Resolution|A JOINT RESOLUTION)\s+(?=[a-z]|RELATING)",
                              body[:end.start() if end else len(body)]))
    if not starts:
        return ""
    t = body[starts[-1].end():end.start() if end else len(body)]
    t = re.split(r"\bSUBJECT:", t)[0]
    if not end:
        t = t[:t.rfind(";")] if ";" in t else ""
    t = re.sub(r"^relating to\b", "relating to", t, flags=re.I)
    # "amending 43A O.S. 2011, Section 3-428, which relates to intoxicated persons" -> "amending the law on
    # intoxicated persons"; then any citation left.
    t = re.sub(r"\b(amending|repealing|renumbering|recreating|reenacting)\b[^;]*?,?\s*which relates? to\b",
               r"\1 the law on", t)
    t = re.sub(r"\bwhich relate to\b", "on", t)
    t = CITE.sub("", t)
    t = re.sub(r"\(?\b\d*[A-Z]?\s*O\.\s?S\.(?:\s?L\.)?(?:\s+Supp\.)?\s+\d{4}\)?,?(?:\s*(?:Sections?|Chapter)\s+[\w.\-]+"
               r"(?:\s*(?:,|and|through)\s*[\w.\-]+(?=[,;)\s]))*)*\)?", "", t)
    t = re.sub(r",?\s*as (?:last )?amended by(?:\s*(?:Sections?|Chapter)\s+[\w.\-]+,?)+", "", t)
    t = re.sub(r"\bSections?\s+[\w.\-]+,\s*Chapter\s+\d+\b", "", t)
    t = re.sub(r"\b(amending|repealing)\s*(?:,\s*[\d.\-]+)+(?:\s*,?\s*and\s*[\d.\-]+)?", r"\1", t)
    t = re.sub(r"\s+([,;.])", r"\1", re.sub(r"\s+", " ", t)).strip(" ;,.")
    items = [i.strip(" ,") for i in t.split(";")]
    items = [re.sub(r"^amending\s*,?\s*which relates? to\b", "amending the law on", i) for i in items]
    items = [i for i in items if i and not STOCK.match(i)]
    out = "; ".join(items).strip()
    out = re.sub(r"^and\s+", "", out)
    if not out:
        return ""
    return out[0].upper() + out[1:] + "."


def what(session):
    """{bill number: long title} for one Legislature (states/ok/light.py's what())."""
    out = {}
    for key, x in ((read().get("bills")) or {}).items():
        s, num = key.split(":", 1)
        t = long_title(x["head"]) if x.get("head") else x.get("text")
        if int(s) == session and t:
            out[num] = t
    return out


if __name__ == "__main__":
    cache = read()
    texts = [(k, x["text"]) for k, x in (cache.get("bills") or {}).items() if x.get("text")]
    print(f"Oklahoma's light texts: {len(texts)} long titles read; "
          f"{sum(1 for x in (cache.get('bills') or {}).values() if 'text' in x and not x['text'])} texts without one")
    left = plan(cache)
    print("Queries left: " + (", ".join(f"{k} {v:,}" for k, v in left.items()) or "none")
          + f" (about {sum(left.values()):,})")
    for k, t in texts[:5]:
        print(f"  {k}: {t[:300]}")
