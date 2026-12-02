#!/usr/bin/env python3
"""Download every bill in a NY legislative session from the Senate Open Legislation API
and save a slimmed copy (no full text or memos) to data/bills_<session>.json, and what each bill does (the purpose
and summary of provisions from the sponsor's memo, Senate bills only: the API has no Assembly memos) to
data/texts_<session>.json, which build_data.py shows as "What it does".

Usage: python3 fetch_bills.py [session_year] [--if-changed]   (default 2025, i.e. the 2025-26 session)
  --if-changed: when the saved copy (data/bills_<session>.json, with the Senate memos it was made with in
  data/senate_memos_<session>.json) is there and the API lists no bill updated since it was made
  (/api/3/bills/updates/<from>/<to>), the bills aren't downloaded again (publish.yml keeps the copy in its cache); "What
  it does" is still written again, with the Assembly memos as they are now. The updates list counts the governor's
  veto and approval messages too, which arrive days after the action (scope "Bill Veto", from VETOMSG files: S8432 of
  2025, vetoed 2025-12-19, its message processed 2026-01-01; checked 2026-11-21), so a message that arrives later is
  downloaded on the next run.
Since 2026-12-01 the API's bill listing no longer returns full bills (full=true answers HTTP 400; migration notes at
legislation.nysenate.gov/static/docs/html/migration.html), so each bill is requested on its own
(/api/3/bills/<session>/<print>?view=no_fulltext, which gives the same record, memos included): with --if-changed only
the bills the updates list names, else every bill (about 25,500 for a session; a first copy that takes more than
NY_BILLS_MINUTES, default 8, waits in data/ny/bills_<session>_partial.json and the next run goes on).
API key comes from the NYSENATE_API_KEY environment variable, or else ~/.nysenate_api_key.
"""
import json, os, re, sys, time, urllib.error, urllib.request, urllib.parse
from datetime import timedelta
from datetime import datetime
from zoneinfo import ZoneInfo

IF_CHANGED = "--if-changed" in sys.argv
_args = [a for a in sys.argv[1:] if not a.startswith("--")]
SESSION = int(_args[0]) if _args else 2025
KEY = os.environ.get("NYSENATE_API_KEY") or open(os.path.expanduser("~/.nysenate_api_key")).read().strip()
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", f"bills_{SESSION}.json")
# A first copy still being made ({"session", "asOf", "bills", "memos"}), in data/ny/ (saved with New York's copy, and
# not read as a session by states/ny/convert.py, which looks for data/bills_<session>.json).
PARTIAL = os.path.join(os.path.dirname(OUT), "ny", f"bills_{SESSION}_partial.json")
# Stop starting new requests after this many minutes; what's read is saved and the rest read on the next run.
BUDGET = float(os.environ.get("NY_BILLS_MINUTES") or 8)


def api(path, **q):
    """One request to the API (/api/3/<path>), retried: its JSON, or None for a 404."""
    url = f"https://legislation.nysenate.gov/api/3/{path}?" + urllib.parse.urlencode({"key": KEY, **q})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:
            err = e
        print(f"  retry {attempt + 1}: {path}: {err}", file=sys.stderr)
        time.sleep(5 * (attempt + 1))
    raise SystemExit(f"failed: {path}")


def list_ids():
    """Every bill's base print number in the session, in the API's order."""
    out, offset, total = [], 1, 1
    while offset <= total:
        d = api(f"bills/{SESSION}", limit=1000, offset=offset, idsOnly="true")
        total = d["total"]
        out += [b["basePrintNo"] for b in d["result"]["items"]]
        offset += 1000
    return out


def get_bill(num):
    """One bill in full, without its text (its memos are kept); None if the API has no such bill."""
    d = api(f"bills/{SESSION}/{num}", view="no_fulltext")
    return d["result"] if d and d.get("success") else None


def items(x):
    return (x or {}).get("items") or []


TEXTS = os.path.join(os.path.dirname(OUT), f"texts_{SESSION}.json")
ASM_MEMOS = os.path.join(os.path.dirname(OUT), "ny", f"assembly_memos_{SESSION}.json")
MEMO_HEAD = re.compile(r"^\s*([A-Z][A-Z ,/&()'.-]{3,}):(?!//)\s*(.*)$")


def memo_of(b):
    """The sponsor's memo of the bill's active version, or ''."""
    am = (b.get("amendments") or {}).get("items", {}).get(b.get("activeVersion") or "") or {}
    return (am.get("memo") or "").replace("\xa0", " ")


def memo_text(memo, vocab):
    """The memo's "PURPOSE ..." and "SUMMARY OF (SPECIFIC) PROVISIONS" sections as paragraphs (not the justification,
    which argues for the bill, nor its history or fiscal note). The memo is wrapped at 72 characters with words broken
    by hyphens: "emer-\ngency" is rejoined, "non-\ncompliance" kept, by which the session's memos use elsewhere."""
    parts, keep = [], False
    para = []

    def flush():
        if para:
            s = para[0]
            for l in para[1:]:
                m, n = re.search(r"(\w+)-$", s), re.match(r"[a-z]\w*", l)
                # Rejoined unless the hyphenated form is the usual one, or the word was already hyphenated ("cost-of-").
                if m and n and not re.search(r"\w-\w+-$", s) and (
                        (m.group(1) + n.group(0)).lower() in vocab or (m.group(1) + "-" + n.group(0)).lower() not in vocab):
                    s = s[:-1] + l
                else:
                    s += ("" if m and n else " ") + l
            parts.append(s)
            para.clear()

    for line in memo.split("\n") + [""]:
        h = MEMO_HEAD.match(line)
        if h:
            flush()
            keep = h.group(1).startswith(("PURPOSE", "SUMMARY"))
            line = h.group(2)
        if not keep:
            continue
        if line.strip():
            para.append(line.strip())
        else:
            flush()
    text = "\n".join(parts)
    # A few memos (budget bills) run to pages: cut at a sentence.
    if len(text) > 5000:
        text = text[:text.rfind(". ", 0, 5000) + 1] + " …"
    return text


def slim(b):
    ver = b.get("activeVersion") or ""
    am = (b.get("amendments") or {}).get("items", {}).get(ver) or {}
    sp = b.get("sponsor") or {}
    mem = sp.get("member") or {}
    st = b.get("status") or {}
    return {
        "printNo": b["basePrintNo"],
        "activeVersion": ver,
        "chamber": (b.get("billType") or {}).get("chamber"),
        "resolution": (b.get("billType") or {}).get("resolution"),
        "title": b.get("title"),
        "summary": b.get("summary"),
        "sponsor": mem.get("fullName"),
        "sponsorShort": mem.get("shortName"),
        "district": mem.get("districtCode"),
        "budget": sp.get("budget"),
        "rules": sp.get("rules"),
        "programInfo": b.get("programInfo"),
        "signed": b.get("signed"),
        "vetoed": b.get("vetoed"),
        # The governor's note when signing, often listing changes agreed for a later bill (a chapter amendment).
        "approvalMemo": (b.get("approvalMessage") or {}).get("text"),
        # The governor's veto message, with the reasons: {year, signer, text}.
        "vetoMemo": next(({"year": m.get("year"), "signer": m.get("signer"), "text": m.get("memoText")}
                          for m in items(b.get("vetoMessages"))), None),
        "adopted": b.get("adopted"),
        "status": {k: st.get(k) for k in ("statusType", "statusDesc", "actionDate", "committeeName", "billCalNo")},
        "milestones": [{"type": m["statusType"], "date": m["actionDate"]} for m in items(b.get("milestones"))],
        "actions": [{"date": a["date"], "chamber": a["chamber"], "text": a["text"]} for a in items(b.get("actions"))],
        "pastCommittees": [{"chamber": c["chamber"], "name": c["name"], "date": c["referenceDate"]} for c in items(b.get("pastCommittees"))],
        "sameAs": [s["basePrintNo"] for s in items(am.get("sameAs"))],
        "substitutedBy": (b.get("substitutedBy") or {}).get("basePrintNo"),
        "lawSection": am.get("lawSection"),
        "lawCode": am.get("lawCode"),
        "actClause": am.get("actClause"),
        "relatedLaws": {k: v.get("items", []) for k, v in ((am.get("relatedLaws") or {}).get("items") or {}).items()},
        "cosponsorCount": len(items(am.get("coSponsors"))),
        "coSponsors": [m["fullName"] for m in items(am.get("coSponsors"))],
        "multiSponsors": [m["fullName"] for m in items(am.get("multiSponsors"))],
        "publishDate": am.get("publishDate"),
        # Senate votes (floor and committee). The API has no Assembly votes; see fetch_assembly_votes.py.
        "votes": [{
            "type": v.get("voteType"),
            "date": v.get("voteDate"),
            "committee": (v.get("committee") or {}).get("name"),
            "printNo": (v.get("billId") or {}).get("printNo"),
            "counts": {k: g.get("size", 0) for k, g in ((v.get("memberVotes") or {}).get("items") or {}).items()},
            "notYes": [[m.get("fullName"), m.get("districtCode"), k]
                       for k, g in ((v.get("memberVotes") or {}).get("items") or {}).items()
                       if k not in ("AYE", "AYEWR") for m in (g.get("items") or [])],
        } for v in items(b.get("votes"))],
        "previousVersions": [{"session": p["session"], "printNo": p["basePrintNo"]} for p in items(b.get("previousVersions"))],
    }


SENATE_MEMOS = os.path.join(os.path.dirname(OUT), f"senate_memos_{SESSION}.json")
NY_TIME = "%Y-%m-%dT%H:%M:%S"


def updated_since(since):
    """The session's bills with an update the API processed since since (New York time, NY_TIME), each once, with the
    time of its first such update, oldest first: [(print number, processed time)]; None if the API can't say."""
    now = datetime.now(ZoneInfo("America/New_York")).strftime(NY_TIME)
    out, seen, offset, total = [], set(), 1, 1
    while offset <= total:
        d = api(f"bills/updates/{since}/{now}", limit=1000, offset=offset, order="ASC")
        if not d or not d.get("success"):
            return None
        total = d.get("total") or 0
        for u in d["result"]["items"]:
            i = u.get("id") or {}
            if i.get("session") == SESSION and i.get("basePrintNo") and i["basePrintNo"] not in seen:
                seen.add(i["basePrintNo"])
                out.append((i["basePrintNo"], (u.get("processedDateTime") or "")[:19]))
        offset += 1000
    return out


def read_bills(bills, memos, todo, stop):
    """Request each bill in todo ([(print number, time)]) on its own, putting it in bills (replacing its old copy) and
    its memo in memos, until the time stop; the ones not reached."""
    at = {b["printNo"]: i for i, b in enumerate(bills)}
    for k, (num, _) in enumerate(todo):
        if time.time() > stop:
            return todo[k:]
        b = get_bill(num)
        if b is None:
            print(f"  {num}: not found", file=sys.stderr)
            continue
        if num in at:
            bills[at[num]] = slim(b)
        else:
            at[num] = len(bills)
            bills.append(slim(b))
        memos[b["basePrintNo"] + (b.get("activeVersion") or "")] = memo_of(b)
        if k % 500 == 499:
            print(f"  {k + 1}/{len(todo)}", file=sys.stderr)
    return []


def write_json(path, data, **kw):
    with open(path + ".tmp", "w") as f:
        json.dump(data, f, **kw)
    os.replace(path + ".tmp", path)


def save(bills, memos, as_of):
    write_json(OUT, {"session": SESSION, "fetched": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M ET"), "bills": bills})
    print(f"wrote {len(bills)} bills to {OUT}", file=sys.stderr)
    write_json(SENATE_MEMOS, {"session": SESSION, "asOf": as_of, "memos": memos}, ensure_ascii=False)


def main():
    # Since 2026-12-01 the API's bill listing no longer returns full bills (full=true answers HTTP 400:
    # legislation.nysenate.gov/static/docs/html/migration.html), so each bill is requested on its own: the ones updated
    # since the saved copy, or every bill for a first copy.
    began = datetime.now(ZoneInfo("America/New_York"))
    stop = time.time() + BUDGET * 60
    # (From an hour before a download began, so an update processed while it ran isn't missed.)
    as_of = (began - timedelta(hours=1)).strftime(NY_TIME)
    try:
        saved = json.load(open(SENATE_MEMOS))
        bills = json.load(open(OUT))["bills"]
        if saved.get("session") != SESSION:
            saved = bills = None
    except (OSError, ValueError, KeyError):
        saved = bills = None
    if IF_CHANGED and bills is not None:
        todo = updated_since(saved["asOf"])
        if todo is None:
            raise SystemExit(f"The API's list of updated bills couldn't be read; kept the {len(bills)} bills saved")
        if not todo:
            print(f"No bill updated since {saved['asOf']}: kept the {len(bills)} bills downloaded then", file=sys.stderr)
            write_texts(bills, saved["memos"])
            return
        print(f"{len(todo)} bills updated since {saved['asOf']}", file=sys.stderr)
        memos = saved["memos"]
        left = read_bills(bills, memos, todo, stop)
        # Bills not reached are read on the next run: the saved time goes back to just before the first of their updates.
        if left:
            print(f"{len(todo) - len(left)} read this run, {len(left)} left for the next", file=sys.stderr)
            as_of = (datetime.fromisoformat(left[0][1]) - timedelta(seconds=1)).strftime(NY_TIME)
        save(bills, memos, as_of)
        write_texts(bills, memos)
        return
    # The whole session. If it takes more than one run, what's read waits in PARTIAL and the next run goes on.
    ids = list_ids()
    if not ids:
        # A new session before its first bills are filed: keep the previous session as current.
        print(f"No bills yet in the {SESSION} session; nothing written.", file=sys.stderr)
        return
    try:
        part = json.load(open(PARTIAL))
        if part.get("session") != SESSION:
            part = None
    except (OSError, ValueError):
        part = None
    bills, memos = (part["bills"], part["memos"]) if part else ([], {})
    as_of = part["asOf"] if part else as_of
    have = {b["printNo"] for b in bills}
    todo = [(n, None) for n in ids if n not in have]
    print(f"{len(ids)} bills in {SESSION} session; {len(todo)} to read", file=sys.stderr)
    left = read_bills(bills, memos, todo, stop)
    if left:
        os.makedirs(os.path.dirname(PARTIAL), exist_ok=True)
        write_json(PARTIAL, {"session": SESSION, "asOf": as_of, "bills": bills, "memos": memos}, ensure_ascii=False)
        print(f"{len(bills)} of {len(ids)} bills read; the rest on the next run ({PARTIAL})", file=sys.stderr)
        return
    save(bills, memos, as_of)
    if part:
        os.remove(PARTIAL)
    write_texts(bills, memos)


def write_texts(out, memos):
    """What each bill does (data/texts_<session>.json), from the Senate sponsors' memos (memos: print number with its
    version -> memo) and the Assembly's."""
    # The Assembly sponsors' memos, downloaded from nyassembly.gov by states/ny/memos.py (on GitHub, into its own saved
    # copy): each Assembly bill's memo for its current version, else for the newest earlier one until that's read.
    asm = {}
    if os.path.exists(ASM_MEMOS):
        by_bill = {}
        for k, m in json.load(open(ASM_MEMOS)).items():
            if m:
                by_bill.setdefault(re.sub(r"(?<=\d)[A-Z]$", "", k), []).append((k, m))
        for b in out:
            if b["chamber"] == "ASSEMBLY":
                n = b["printNo"] + (b["activeVersion"] or "")
                older = sorted((k, m) for k, m in by_bill.get(b["printNo"], []) if k <= n)
                if older:
                    asm[n] = older[-1][1]
    # Words as the memos write them, and each hyphenated pair within longer ones ("of-living" from "cost-of-living").
    vocab = {w.lower() for m in list(memos.values()) + list(asm.values()) for w in re.findall(r"[A-Za-z]+(?:-[A-Za-z]+)*", m)}
    vocab |= {f"{a}-{b}" for w in vocab if w.count("-") > 1 for a, b in zip(w.split("-"), w.split("-")[1:])}
    texts = {n: {"statement": t, "label": "From the Senate sponsor's memo."}
             for n, t in ((n, memo_text(m, vocab)) for n, m in memos.items() if m) if t}
    texts.update({n: {"statement": t, "label": "From the Assembly sponsor's memo."}
                  for n, t in ((n, memo_text(m, vocab)) for n, m in asm.items()) if t})
    with open(TEXTS + ".tmp", "w") as f:
        json.dump(texts, f, ensure_ascii=False)
    os.replace(TEXTS + ".tmp", TEXTS)
    print(f"wrote what {len(texts)} bills do to {TEXTS}", file=sys.stderr)


if __name__ == "__main__":
    main()
