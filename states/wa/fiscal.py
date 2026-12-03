#!/usr/bin/env python3
"""Washington: each bill's fiscal note from the Office of Financial Management's Fiscal Note System (2026-12-03,
notes/fiscal-notes-survey.md). fnspublic.ofm.wa.gov has no robots.txt (404).

The list: the public search's own data request, one POST a biennium (https://fnspublic.ofm.wa.gov/fnspublicsearch/dosearch,
SessionYear = the Legislature's number, 69 for 2025-26, BillNumber empty, RequestType "bill") returns every note package
of the biennium (2025-26: 5,728 for 2,351 bills): packageId, BillId ("SHB 1308", "1308 ESHB .PL"), BillType ("Final",
"Partial", "Revised"), AmendmentName (a note on an amendment), ProposedFlag ("Y": a proposed substitute), PublishedDate.
Kept in data/wa/<session>/fiscal_list.json (the current biennium's each run, a finished one once). The bill's newest
note on the bill itself (not an amendment's or a proposed substitute's) is linked:
https://fnspublic.ofm.wa.gov/FNSPublicSearch/GetPDF?packageID=74044. The Legislature's bill records only flag whether a
note was asked for (StateFiscalNote).

The PDF is one of four forms: OFM's "Multiple Agency Fiscal Note Summary" (several agencies), an "Individual State
Agency Fiscal Note" (one agency, credited to it), a "Judicial Impact Fiscal Note" (the courts') or a "Department of
Revenue Fiscal Note" (the last two: the link alone). `read()` keeps, from the
first page's tables, the state's Total $ for each biennium of cash receipts, operating expenditures and capital (the
Total column, all funds; NONE is 0) and whether any state agency's line says its cost is indeterminate or the note isn't
in yet (local governments' lines aren't counted: the line is about the state). The headline uses the first biennium (the
one the bill was in):
  all three sections 0 in every biennium, nothing indeterminate -> "No cost to the state"
  operating cost only         -> "Costs the state about $7.7 million over two years (2025–27)"
  cost and receipts both up   -> "Costs the state about $130,000 and brings in about $34,000 over two years (2023–25)"
  cost, receipts down         -> "Costs the state about $5.6 million and lowers its revenue by about $137 million over ..."
  receipts only               -> "Raises (Lowers) the state's revenue by about $X over two years (2025–27)"
  savings only                -> "Saves the state about $X over two years (2025–27)"
Anything else gets the link alone: a "Partial" note, any state line indeterminate, capital costs, a first biennium of 0
with costs later, a row whose sign changes between bienniums (SB 6129 of 2026, a cigarette tax: -$523,000, then +$106
million), other mixes. `main()` (fetch.py's end, on GitHub only: about 2,300 notes a biennium, 2 s apart,
ten minutes a run, each package once) keeps {packageId: read()} in data/wa/<session>/fiscalnotes.json.
"""
import glob, json, os, re, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.wa import profile as P

SITE = "https://fnspublic.ofm.wa.gov"
BY = "Office of Financial Management"
AGENT = "statebilltracker.org data fetch"
NUM = r"\(?-?[\d,]*\.?\d+\)?"


def legislature(session):
    """The Legislature's number the search uses: 69 for 2025-26."""
    return (session - 1887) // 2


def list_path(session):
    return os.path.join(P.DATA, str(session), "fiscal_list.json")


def cache_path(session):
    return os.path.join(P.DATA, str(session), "fiscalnotes.json")


def pdf_url(pid):
    return f"{SITE}/FNSPublicSearch/GetPDF?packageID={pid}"


def fetch_list(session):
    body = urllib.parse.urlencode({"SessionYear": legislature(session), "BillNumber": "", "BillTitle": "",
                                   "RequestType": "bill"}).encode()
    req = urllib.request.Request(f"{SITE}/fnspublicsearch/dosearch", data=body, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=180) as r:
        rows = json.loads(r.read())["data"]
    keep = ("packageId", "BillId", "BillType", "AmendmentName", "ProposedFlag", "PublishedDate")
    rows = [{k: x.get(k) for k in keep} for x in rows]
    if rows or not os.path.exists(list_path(session)):
        os.makedirs(os.path.dirname(list_path(session)), exist_ok=True)
        json.dump(rows, open(list_path(session) + ".tmp", "w"))
        os.replace(list_path(session) + ".tmp", list_path(session))
    print(f"fiscal notes {session}: {len(rows)} packages listed")


def newest(session):
    """Bill file stem ("HB1308") -> (packageId, BillType) of its newest note on the bill itself."""
    try:
        rows = json.load(open(list_path(session)))
    except (OSError, ValueError):
        return {}
    stems = {re.sub(r"\D", "", os.path.basename(f)[:-5]): os.path.basename(f)[:-5]
             for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json"))}
    best = {}
    for x in rows:
        if (x.get("AmendmentName") or "").strip() or x.get("ProposedFlag") == "Y":
            continue
        m = re.search(r"\b(\d{4})\b", x.get("BillId") or "")
        stem = stems.get(m.group(1)) if m else None
        if not stem:
            continue
        when = int(re.sub(r"\D", "", x.get("PublishedDate") or "") or 0)
        if stem not in best or (when, x["packageId"]) > best[stem][0]:
            best[stem] = ((when, x["packageId"]), x["packageId"], x.get("BillType") or "")
    return {b: (pid, kind) for b, (_, pid, kind) in best.items()}


def _val(s):
    s = s.replace(",", "")
    neg = s.startswith("(") or s.startswith("-")
    v = float(s.strip("()-"))
    return -v if neg else v


def _section(t, start, ends):
    i = t.find(start)
    if i < 0:
        return None
    j = min([k for k in (t.find(e, i + len(start)) for e in ends) if k > 0] or [len(t)])
    return t[i + len(start):j]


def _totals(sec, per_biennium):
    """The section's first Total $ row -> the Total column of each biennium; [] when it says NONE; None when unreadable."""
    if sec is None:
        return None
    m = re.search(r"^\s*Total \$(.*)$", sec, re.M)
    if not m:
        return [] if re.match(r"\s*NONE\b", sec) else None
    vals = [_val(v) for v in re.findall(NUM, m.group(1))]
    if not per_biennium:  # multi-agency: three bienniums, the Total column last in each
        if len(vals) % 3:
            return None
        k = len(vals) // 3
        return [vals[k - 1], vals[2 * k - 1], vals[3 * k - 1]]
    return vals[-3:] if len(vals) == 5 else None  # individual: FY, FY, then three bienniums


def _state_lines_unsure(sec):
    return any(re.search(r"indeterminate|not available|see discussion|see individual", ln, re.I)
               and not re.search(r"Local Gov|Loc School", ln) for ln in (sec or "").splitlines())


def read(text):
    """What the note's first page says (see the module's notes); {"form": ...} alone when it isn't one of the two
    agency forms."""
    head = text[:400]
    if "Multiple Agency Fiscal Note Summary" in head:
        form = "multi"
        stop = text.find("Estimated Capital Budget Breakout")
        t = text[:stop] if stop > 0 else text[:20000]
        rec = _section(t, "Estimated Cash Receipts", ["Estimated Operating Expenditures"])
        exp = _section(t, "Estimated Operating Expenditures", ["Estimated Capital Budget Expenditures"])
        cap = _section(t, "Estimated Capital Budget Expenditures", ["Estimated Capital Budget Breakout"])
        per, by = False, BY
    elif "Individual State Agency Fiscal Note" in head:
        form = "agency"
        stop = text.find("The cash receipts and expenditure estimates")
        t = text[:stop] if stop > 0 else ""
        rec = _section(t, "Estimated Cash Receipts to:", ["Estimated Operating Expenditures from:"])
        exp = _section(t, "Estimated Operating Expenditures from:", ["Estimated Capital Budget Impact:"])
        cap = _section(t, "Estimated Capital Budget Impact:", ["\x00"])
        per = True
        m = re.search(r"Agency:\s*\d+-(.+?)\s*$", text[:600], re.M)
        by = m.group(1).strip() if m else ""
        nxt = text[m.end():m.end() + 300].splitlines()[1:2] if m else []
        if nxt and re.match(r"\s{40,}\S", nxt[0]) and not re.search(r"Part I", nxt[0]):
            by += " " + nxt[0].strip()
    else:
        m = re.match(r"\s*(.+?Fiscal Note)", text)
        return {"form": m.group(1).strip() if m else "other"}
    out = {"form": form, "by": by}
    b = re.search(r"(\d{4})-(\d{2})", exp or t)
    out["b"] = b.group(0) if b else ""
    out["rec"], out["exp"], out["cap"] = _totals(rec, per), _totals(exp, per), _totals(cap, per)
    out["unsure"] = any(_state_lines_unsure(s) for s in (rec, exp, cap))
    if out["exp"] is None or out["rec"] is None:
        out["unsure"] = True
    if os.environ.get("BRANCH_RUN"):
        out["words"] = re.sub(r"[ \t]+", " ", t)[:6000]
    return out


def headline(r):
    if not r or r.get("unsure") or r.get("form") not in ("multi", "agency"):
        return ""
    rec, exp, cap = r.get("rec") or [0, 0, 0], r.get("exp") or [0, 0, 0], r.get("cap") or [0, 0, 0]
    if any(cap):
        return ""
    if not any(rec) and not any(exp):
        return F.line("none")
    e, g = exp[0], rec[0]
    if (any(exp) and not e) or (any(rec) and not g):
        return ""  # (the cost begins in a later biennium: the link alone)
    if any(x * e < 0 for x in exp) or any(x * g < 0 for x in rec):
        return ""  # (a loss now, a gain later: SB 6129 of 2026's cigarette tax, -$523,000 then +$106 million)
    b = r.get("b") or ""
    when = f" over two years ({b[:4]}–{b[5:]})" if re.fullmatch(r"\d{4}-\d{2}", b) else ""
    if not when:
        return ""
    if e > 0 and g < 0:
        return f"Costs the state about {F.dollars(e)} and lowers its revenue by about {F.dollars(g)}{when}"
    if e > 0 and g > 0:
        return f"Costs the state about {F.dollars(e)} and brings in about {F.dollars(g)}{when}"
    if e > 0 and not g:
        return f"Costs the state about {F.dollars(e)}{when}"
    if e < 0 and not g:
        return f"Saves the state about {F.dollars(e)}{when}"
    if g and not e:
        return f"{'Raises' if g > 0 else 'Lowers'} the state's revenue by about {F.dollars(g)}{when}"
    return ""


TIP = ("The Office of Financial Management's summary of the state agencies' own estimates (all funds), for the "
       "state's two-year budget, July to June. A new note is written as the bill changes.")
KIND = {"Judicial Impact Fiscal Note": "Judicial impact note"}
OTHER_BY = {"Judicial Impact Fiscal Note": "Administrative Office of the Courts",
            "Department of Revenue Fiscal Note": "Department of Revenue"}


def notes(session):
    have = F.load(cache_path(session))
    out = {}
    for bill, (pid, kind) in newest(session).items():
        r = have.get(str(pid)) or {}
        c = headline(r) if kind != "Partial" else ""
        by = r.get("by") or OTHER_BY.get(r.get("form")) or BY
        tip = TIP if c and r.get("form") == "multi" else (f"The {by}'s estimate, for the state's two-year budget, July "
                                                           "to June. A new note is written as the bill changes." if c else "")
        out[bill] = F.note(pdf_url(pid), by, c, "", tip, KIND.get(r.get("form"), ""))
    return out


def main(sessions, minutes=10):
    """Each biennium's list (the current one each run, a finished one once), then the newest notes not read yet, the
    current biennium first, 2 s apart."""
    for s in sessions:
        if s + 2 >= time.localtime().tm_year or not os.path.exists(list_path(s)):  # (a biennium's list, through the year after)
            try:
                fetch_list(s)
            except Exception as e:  # noqa: BLE001  (the next run tries again)
                print(f"fiscal notes {s}: list failed ({type(e).__name__}: {e})")
            time.sleep(2)
    stop = time.time() + minutes * 60
    for s in sorted(sessions, reverse=True):
        left = max(0.0, (stop - time.time()) / 60)
        if not left:
            break
        todo = [pdf_url(pid) for pid, _ in newest(s).values()]
        have = F.load(cache_path(s))
        todo = [u for u in todo if u.rsplit("=", 1)[1] not in have]
        if not todo:
            continue
        # (read_pdfs keys by address; kept here by package id, so the file stays small and readable)
        tmp = cache_path(s) + ".urls"
        F.read_pdfs(todo, tmp, read, left, 2.0, f"fiscal notes {s}")
        got = F.load(tmp)
        have.update({u.rsplit("=", 1)[1]: v for u, v in got.items()})
        json.dump(have, open(cache_path(s) + ".tmp", "w"))
        os.replace(cache_path(s) + ".tmp", cache_path(s))
        os.remove(tmp)


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [P.session_of(time.localtime().tm_year)])
