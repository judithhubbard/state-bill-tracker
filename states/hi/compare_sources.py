"""Usage: python3 -m states.hi.compare_sources [year ...] (default 2024 2025).
Compare the Legislature's own pages (data/hi/capitol/<year>/bills) with Open States' records (data/hi/<year>/bills)
for the bills read from both: raw lines, fields, and the converter's records."""
import glob, json, os, re, sys
from collections import Counter
sys.path.insert(0, os.getcwd())
from states.hi import convert as C, capitol as CAP

w = lambda s: re.sub(r"\s+", " ", s or "").strip()
years = [int(a) for a in sys.argv[1:]] or [2024, 2025]
tot = Counter()
diffs = []
for y in years:
    sess = y if y % 2 else y - 1
    for f in sorted(glob.glob(os.path.join(CAP.folder(y), "bills", "*.json"))):
        k = os.path.basename(f)[:-5]
        cap = json.load(open(f))
        os_ = C.load(os.path.join(C.P.DATA, str(y), "bills", f"{k}.json"))
        if not os_:
            tot["not in Open States"] += 1
            diffs.append((y, k, "not in Open States"))
            continue
        tot["bills"] += 1
        la = [(a["date"], a["organization"]["classification"], w(a["description"])) for a in os_["actions"]]
        lb = [(a["date"], a["organization"]["classification"], w(a["description"])) for a in cap["actions"]]
        tot["lines OS"] += len(la)
        tot["lines capitol"] += len(lb)
        if la == lb:
            tot["lines identical"] += 1
        elif Counter(la) == Counter(lb):
            tot["lines same, order differs"] += 1
        else:
            extra = Counter(lb) - Counter(la)
            miss = Counter(la) - Counter(lb)
            tot["lines differ"] += 1
            diffs.append((y, k, "lines", list(extra.items())[:3], list(miss.items())[:3]))
        if w(os_.get("title")) != w(cap.get("title")):
            tot["title differs"] += 1
            diffs.append((y, k, "title", os_.get("title"), cap.get("title")))
        da = w(next((a["abstract"] for a in os_.get("abstracts") or []), ""))
        db = w(next((a["abstract"] for a in cap.get("abstracts") or []), ""))
        if da != db:
            tot["description differs"] += 1
            diffs.append((y, k, "desc", da[:120], db[:120]))
        sa = [(s["name"], s["primary"]) for s in os_["sponsorships"]]
        sb = [(s["name"], s["primary"]) for s in cap["sponsorships"]]
        if sa != sb:
            tot["sponsors differ"] += 1
            diffs.append((y, k, "sponsors", sa, sb))
        if sorted(os_.get("subject") or []) != sorted(cap.get("subject") or []):
            tot["subjects differ"] += 1
            diffs.append((y, k, "subjects", os_.get("subject"), cap.get("subject")))
        # The converter's records
        ra = C.record(sess, k, os_, {})
        rb = C.record(sess, k, cap, {})
        for fld in ("stage", "passedS", "passedA", "chapter", "differ", "conf", "itemVeto", "title", "summary", "comm",
                    "topics", "keyDates", "budget", "commFate", "comms", "first", "last"):
            if ra.get(fld) != rb.get(fld):
                tot[f"record {fld} differs"] += 1
                diffs.append((y, k, fld, ra.get(fld), rb.get(fld)))
        va = [(v[0], v[1], v[3], v[4], v[5], sorted(map(tuple, v[6]))) for v in ra["votes"]]
        vb = [(v[0], v[1], v[3], v[4], v[5], sorted(map(tuple, v[6]))) for v in rb["votes"]]
        tot["votes OS"] += len(va)
        tot["votes capitol"] += len(vb)
        if va != vb:
            tot["record votes differ"] += 1
            diffs.append((y, k, "votes", len(va), len(vb)))
        if ra["vers"][0]["actions"] != rb["vers"][0]["actions"]:
            tot["record history differs"] += 1
        tot[f"stage {rb['stage']}"] += 1
        if cap.get("capitol", {}).get("companion"):
            tot["has companion"] += 1
for k, v in sorted(tot.items()):
    print(f"{k}: {v}")
print()
for d in diffs[:60]:
    print(d)
