#!/usr/bin/env python3
"""The places each district covers, for legislators' pages ("Represents Ithaca, Dryden and Lansing, in Tompkins and
Cortland counties": build_data.py's represents(); 2026-12-13, the owner: so searches like "Ithaca legislators" find them).

For each state's Senate and lower-house districts, and Congress's House districts: its largest towns (by people living in
the part of the town inside the district: the town's population times the share of its land there) and the counties they
are in. From files already on the site, in each state's own district numbers, and one Census Bureau file:
- data/<st>/district_towns.json (each state's towns.py: each town and the districts that cover it, with the share of its
  land in each), data/us/district_towns.json for Congress;
- New York, which has no towns file (its "Where you live" picks a county): the Census Bureau's 2024 district-to-town
  relationship files (www2.census.gov/geo/docs/maps-data/data/rel2020/cd-sld/, tab20_sldu202420_cousub20_st36.txt and
  sldl; New York's towns, cities and New York City's boroughs);
- the towns' and counties' populations: the Census Bureau's estimates for cities and towns, sub-est2024.csv
  (www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/; incorporated places and towns; census-
  designated places aren't in it, so a district of only those, as Hawaii's, shows its counties alone);
- the counties each town is in: states/place_counties.json (tools/place_counties.py).
A town whose name two towns of the state share (Pennsylvania's many "Union township"s) has no single population and is
left out of the ranking. Districts are fixed until the 2032 redistricting, so this is run once and the file kept in git.

Writes states/district_places.json: {st: {"S": {district: [[towns], [counties]]}, "L": {...}}} (L: the lower house;
Congress's "L" keys are its district codes, 100 times the state's FIPS code plus the district).
Usage: python3 tools/district_places.py [folder for the Census files]
"""
import csv, io, json, os, re, subprocess, sys
from collections import defaultdict

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
POP_URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024.csv"
REL_URL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/cd-sld/tab20_{h}202420_cousub20_st36.txt"
KIND = re.compile(r" (?:city and borough|charter township|unified government|metropolitan government|consolidated government|"
                  r"city|town|village|borough|township|Township|plantation|municipality|CDP|gore|grant|location|purchase|"
                  r"unorganized territory|reservation|\(balance\))+$")
COUNTYISH = re.compile(r" (?:County|Parish|Borough|Census Area|City and Borough|Municipality)$")
TOWNS, COUNTIES = 3, 3


def get(url, path):
    if not os.path.exists(path):
        subprocess.run(["curl", "-sSf", "--max-time", "300", "-o", path, url], check=True)
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def base(name):
    return KIND.sub("", name).strip()


def plural(cs):
    """"Tompkins and Cortland counties", "Kings County", "Orleans Parish"."""
    if not cs:
        return ""
    word = {"County": "counties", "Parish": "parishes"}
    kinds = {COUNTYISH.search(c).group(0).strip() if COUNTYISH.search(c) else "" for c in cs}
    if len(cs) == 1 or len(kinds) != 1 or next(iter(kinds)) not in word:
        return cs[0] if len(cs) == 1 else ", ".join(cs[:-1]) + " and " + cs[-1]
    k = next(iter(kinds))
    names = [COUNTYISH.sub("", c) for c in cs]
    return (", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]) + " " + word[k]


def main(folder):
    os.makedirs(folder, exist_ok=True)
    pops = list(csv.DictReader(io.StringIO(get(POP_URL, os.path.join(folder, "sub-est2024.csv")))))
    fips = {r["STNAME"]: r["STATE"] for r in pops if r["SUMLEV"] == "040"}
    pc = json.load(open(os.path.join(HERE, "states", "place_counties.json")))
    st_of = {**{v["n"]: k for k, v in pc.items()}, "New York": "ny", "New_York": "ny"}
    # Populations: by state FIPS, each town's name as the Census writes it ("Dryden town") and its name alone ("Dryden"),
    # None when two towns share it; counties by name; New York's towns by county and town code.
    by_name, county_pop, cousub, places_only = defaultdict(dict), defaultdict(dict), {}, defaultdict(dict)
    county_code = {(r["STATE"], r["COUNTY"]): r["NAME"] for r in pops if r["SUMLEV"] == "050"}
    for r in pops:
        p = int(r["POPESTIMATE2024"] or 0)
        if r["SUMLEV"] == "050":
            county_pop[r["STATE"]][r["NAME"]] = p
        elif r["SUMLEV"] in ("162", "061", "171"):
            if r["SUMLEV"] == "162":
                # (Congress's towns file names places alone: matched only to places, never to a town of the same name.)
                q = places_only[r["STATE"]]
                q[base(r["NAME"])] = None if base(r["NAME"]) in q else (p,)
            if r["SUMLEV"] == "061":
                cousub[(r["STATE"], r["COUNTY"], r["COUSUB"])] = (r["NAME"], p)
            for k in {r["NAME"], base(r["NAME"])}:
                d = by_name[r["STATE"]]
                # (A place that is also its own town, as New England's, counts once: the larger figure.)
                if k in d and d[k] is not None and (d[k][1] != r["SUMLEV"] and d[k][2] == r.get("COUNTY", "")):
                    d[k] = (max(d[k][0], p), d[k][1], d[k][2])
                elif k in d and d[k] is not None and d[k][0] != p:
                    d[k] = None if r["SUMLEV"] == d[k][1] else (max(d[k][0], p), d[k][1], d[k][2])
                elif k not in d:
                    d[k] = (p, r["SUMLEV"], r["COUNTY"])
    # (New York's towns' counties, for Congress's districts there: place_counties.json leaves New York out.)
    nyc = defaultdict(set)
    for (s, c, _), (name, _) in cousub.items():
        if s == fips.get("New York"):
            nyc[base(name)].add(county_code.get((s, c), ""))
    _PCO["ny"] = {k: {x for x in v if x} for k, v in nyc.items()}
    out = {}
    # (New York isn't in place_counties.json, which has its own table: its towns come with their counties here.)
    for st in sorted(set(pc) | {"ny"}):
        sname = pc[st]["n"] if st in pc else "New York"
        sf = fips.get(sname.replace("_", " "))
        if not sf:
            continue
        place_cos = place_cos_of(pc, st)
        weights = {"S": defaultdict(lambda: defaultdict(float)), "L": defaultdict(lambda: defaultdict(float))}
        cweights = {"S": defaultdict(lambda: defaultdict(float)), "L": defaultdict(lambda: defaultdict(float))}
        path = os.path.join(HERE, "data", st, "district_towns.json")
        if st == "ny":
            for h, key in (("sldu", "S"), ("sldl", "L")):
                text = get(REL_URL.format(h=h), os.path.join(folder, f"ny_{h}.txt")).lstrip("﻿")
                rows = list(csv.DictReader(io.StringIO(text), delimiter="|"))
                for r in rows:
                    d = r[f"GEOID_{h.upper()}2024_20"][-3:]
                    g = r["GEOID_COUSUB_20"]
                    if not d.isdigit() or len(g) != 10 or r["MTFCC_COUSUB_20"] != "G4040":
                        continue
                    name, p = cousub.get((g[:2], g[2:5], g[5:]), ("", 0))
                    if not name and r["NAMELSAD_COUSUB_20"].endswith(" borough"):
                        # (New York City's boroughs, each its own county, aren't governments: not in the towns'
                        # estimates. The county's population is the borough's.)
                        name, p = r["NAMELSAD_COUSUB_20"], county_pop[sf].get(county_code.get((g[:2], g[2:5]), ""), 0)
                    land = int(r["AREALAND_COUSUB_20"] or 0)
                    share = int(r["AREALAND_PART"] or 0) / land if land else 0
                    if not name or share < 0.005:
                        continue
                    w = p * share
                    county = county_code.get((g[:2], g[2:5]), "")
                    weights[key][str(int(d))][base(name)] += w
                    if county:
                        cweights[key][str(int(d))][county] += w
        elif os.path.exists(path):
            for t in json.load(open(path)):
                # (Three items: one set of districts for both houses, as Arizona's, Idaho's, New Jersey's and
                # Washington's, or a one-house legislature, Nebraska's.)
                name, _, sen, low = (t[0], t[1], t[2], t[2]) if len(t) == 3 else t[:4]
                if COUNTYISH.search(name):
                    p = county_pop[sf].get(name, 0)
                    for key, ds in (("S", sen), ("L", low)):
                        for d, pct in ds or []:
                            cweights[key][str(d)][name] += p * (pct or 1) / 100
                    continue
                hit = by_name[sf].get(name) or by_name[sf].get(base(name))
                if not hit:
                    continue
                p = hit[0]
                cos = sorted(place_cos.get(base(name), ()))
                for key, ds in (("S", sen), ("L", low)):
                    for d, pct in ds or []:
                        w = p * (pct or 0) / 100
                        if pct < 1:
                            continue  # (a sliver along a boundary)
                        weights[key][str(d)][base(name)] += w
                        for c in cos:
                            cweights[key][str(d)][c] += w / len(cos)
        else:
            continue
        res = {}
        for key in ("S", "L"):
            ds = sorted(set(weights[key]) | set(cweights[key]), key=lambda x: (len(x), x))
            res[key] = {}
            for d in ds:
                ws = sorted(weights[key][d].items(), key=lambda x: -x[1])
                towns = [n for n, w in ws if w >= 500][:TOWNS]
                cs = [c for c, w in sorted(cweights[key][d].items(), key=lambda x: -x[1]) if w > 0][:COUNTIES + 1]
                res[key][d] = [towns, cs]
        out[st] = res
    # Congress: its House districts, from data/us/district_towns.json (["Abanda", "Alabama", [[1, 100]], [[103, 100]]]).
    us = defaultdict(lambda: defaultdict(float))
    usc = defaultdict(lambda: defaultdict(float))
    for name, sname, _, low in json.load(open(os.path.join(HERE, "data", "us", "district_towns.json"))):
        sf = fips.get(sname)
        st = st_of.get(sname.replace(" ", "_")) or st_of.get(sname)
        hit = sf and places_only[sf].get(base(name))
        if not hit or not st:
            continue
        cos = sorted(place_cos_of(pc, st).get(base(name), ()))
        for d, pct in low or []:
            if pct < 1:
                continue
            w = hit[0] * pct / 100
            us[str(d)][base(name)] += w
            for c in cos:
                usc[str(d)][c] += w / len(cos)
    out["us"] = {"L": {d: [[n for n, w in sorted(us[d].items(), key=lambda x: -x[1]) if w >= 500][:TOWNS],
                           [c for c, w in sorted(usc[d].items(), key=lambda x: -x[1])][:COUNTIES + 1]] for d in sorted(us, key=int)}}
    json.dump(out, open(os.path.join(HERE, "states", "district_places.json"), "w"), ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    print({st: sum(len(v) for v in d.values()) for st, d in out.items()})


_PCO = {}


def place_cos_of(pc, st):
    if st not in pc:
        return _PCO.get(st, {})
    if st not in _PCO:
        m = defaultdict(set)
        for name, kind, idx in pc[st]["p"]:
            for i in idx:
                m[name].add(pc[st]["c"][i])
        _PCO[st] = m
    return _PCO[st]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, ".census"))
