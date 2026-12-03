"""Temporary (branch test only): fetch a sample of Alaska fiscal notes for bills without a lead."""
import json, os, random, subprocess, time, urllib.request
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
out = "probe_out"
os.makedirs(out, exist_ok=True)
picked = []
for first in (2025, 2023):
    try:
        texts = json.load(open(f"data/ak/texts_{first}.json"))
    except Exception as e:
        print("no texts", first, e)
        texts = {}
    d = f"data/ak/{first}/bills"
    miss = []
    for f in sorted(os.listdir(d)):
        rec = json.load(open(os.path.join(d, f)))
        k = f[:-5]
        if k in texts or not rec.get("FiscalNotes"):
            continue
        miss.append((k, rec))
    print(first, "bills without a lead and with notes:", len(miss), "texts:", len(texts))
    random.seed(first)
    for k, rec in random.sample(miss, min(22, len(miss))):
        key = lambda n: ((n.get("PublishedDate") or "")[6:] + (n.get("PublishedDate") or "")[:5], n.get("Url") or "")
        fns = sorted(rec["FiscalNotes"], key=key)
        picked.append((first, k, fns[-1]["Url"], rec.get("ShortTitle"), fns[-1].get("Preparer")))
        if len(fns) > 1:
            picked.append((first, k, fns[0]["Url"], rec.get("ShortTitle"), fns[0].get("Preparer")))
json.dump(picked, open(f"{out}/picked.json", "w"), indent=1)
for first, k, url, t, prep in picked:
    name = f"{out}/{first}_{k}_{url.rsplit('/', 1)[-1]}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": AGENT})
        body = urllib.request.urlopen(req, timeout=60).read()
        open(name, "wb").write(body)
        txt = subprocess.run(["pdftotext", "-layout", name, "-"], capture_output=True, text=True).stdout
        open(name + ".txt", "w").write(txt)
        print("ok", k, url, len(body), len(txt))
    except Exception as e:
        print("fail", k, url, e)
    time.sleep(3)
# run 2
