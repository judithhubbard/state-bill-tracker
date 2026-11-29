#!/usr/bin/env python3
"""Each state's counties and the counties each of its cities, towns, villages, boroughs and townships is in, for
states/places.py (which ties a bill about one place to its county, for "Hide bills about other places").

From the Census Bureau's 2020 reference files (www2.census.gov/geo/docs/reference/codes2020/, no key needed):
national_county2020.txt (every county, parish, borough, census area and independent city), national_place_by_county2020.txt
(incorporated places, and census-designated places, unincorporated communities, marked "CDP": their names are mostly ordinary
words, so they only tie a visitor's community to its county) and national_cousub2020.txt (county subdivisions that are governments: townships, New England's towns).
The boundaries change little, so this is run once and the file kept in git. New York has its own table (fetch_places.py).

Writes states/place_counties.json: {"ca": {"n": "California", "c": ["Alameda County", ...], "p": [["Los Angeles", "city", [18]], ...]}, ...}:
"n" the state's name, "c" its counties as the Census names them; "p" each place's name without its kind, its kind ("city", "town",
"village", "borough", "township", "plantation", "CDP"; a name of two kinds, Paradise town and Paradise CDP, has a row for each), and the counties it's in (indexes into "c").
Usage: python3 tools/place_counties.py [folder with the three files already downloaded]
"""
import collections, json, os, re, subprocess, sys

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BASE = "https://www2.census.gov/geo/docs/reference/codes2020/"
FILES = ("national_county2020.txt", "national_place_by_county2020.txt", "national_cousub2020.txt")
KINDS = ("city and borough", "city", "town", "village", "borough", "township", "plantation", "municipality", "corporation")
NAMES = dict(x.split(":") for x in (
    "AL:Alabama AK:Alaska AZ:Arizona AR:Arkansas CA:California CO:Colorado CT:Connecticut DE:Delaware DC:District_of_Columbia "
    "FL:Florida GA:Georgia HI:Hawaii ID:Idaho IL:Illinois IN:Indiana IA:Iowa KS:Kansas KY:Kentucky LA:Louisiana ME:Maine "
    "MD:Maryland MA:Massachusetts MI:Michigan MN:Minnesota MS:Mississippi MO:Missouri MT:Montana NE:Nebraska NV:Nevada "
    "NH:New_Hampshire NJ:New_Jersey NM:New_Mexico NC:North_Carolina ND:North_Dakota OH:Ohio OK:Oklahoma OR:Oregon "
    "PA:Pennsylvania RI:Rhode_Island SC:South_Carolina SD:South_Dakota TN:Tennessee TX:Texas UT:Utah VT:Vermont VA:Virginia "
    "WA:Washington WV:West_Virginia WI:Wisconsin WY:Wyoming").replace("_", "~").split())
SKIP_STATES = {"NY", "PR", "AS", "GU", "MP", "UM", "VI"}


def rows(folder, name):
    path = os.path.join(folder, name) if folder else None
    if path and os.path.exists(path):
        text = open(path, encoding="utf-8-sig", errors="replace").read()
    else:
        text = subprocess.run(["curl", "-sSf", "--max-time", "120", BASE + name], capture_output=True, check=True).stdout.decode("utf-8-sig", "replace")
    lines = [l.split("|") for l in text.splitlines() if l.strip()]
    return [dict(zip(lines[0], l)) for l in lines[1:]]


def split_name(full):
    """("Los Angeles", "city") from "Los Angeles city"; consolidated governments' short names too."""
    n = re.sub(r"\s*\(balance\)$", "", full).strip()
    n = re.sub(r"\s+(?:unified|consolidated|metropolitan|metro) government$", "", n)
    n = re.sub(r" charter township$", " township", n)  # (Michigan's)
    for k in KINDS:
        if n.endswith(" " + k):
            return [(n[: -len(k) - 1], "city" if k in ("municipality", "corporation", "city and borough") else k)]
    # "Athens-Clarke County", "Louisville/Jefferson County", "Nashville-Davidson", "Butte-Silver Bow": the city's own name.
    first = re.split(r"[-/]", n)[0]
    return [(n, "city")] + ([(first, "city")] if first != n else [])


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    counties = collections.defaultdict(list)
    for r in rows(folder, FILES[0]):
        if r["STATE"] not in SKIP_STATES:
            counties[r["STATE"]].append(r["COUNTYNAME"])
    places = collections.defaultdict(lambda: collections.defaultdict(set))  # state -> (name, kind) -> counties
    for r in rows(folder, FILES[1]):
        if r["STATE"] in SKIP_STATES:
            continue
        if r["TYPE"] != "INCORPORATED PLACE":
            # Census-designated places, kind "CDP": only to tie a visitor's community to its county ("Find your
            # legislators" lists them in Alaska, Florida, Hawaii ...); states/places.py never reads them in titles.
            if r["TYPE"] == "CENSUS DESIGNATED PLACE" and r["PLACENAME"].endswith(" CDP"):
                places[r["STATE"]][(r["PLACENAME"][:-4], "CDP")].add(r["COUNTYNAME"])
            continue
        for name, kind in split_name(r["PLACENAME"]):
            places[r["STATE"]][(name, kind)].add(r["COUNTYNAME"])
    for r in rows(folder, FILES[2]):
        # Townships and New England's towns that are governments (T1, T5); not statistical divisions, and not those
        # that are also places (C5: listed above).
        if r["STATE"] in SKIP_STATES or not r["CLASSFP"].startswith("T") or r["FUNCSTAT"] not in ("A", "B", "C"):
            continue
        for name, kind in split_name(r["COUSUBNAME"]):
            places[r["STATE"]][(name, kind)].add(r["COUNTYNAME"])
    out = {}
    for st in sorted(counties):
        cs = sorted(set(counties[st]))
        idx = {c: i for i, c in enumerate(cs)}
        ps = [[name, kind, sorted(idx[c] for c in cty if c in idx)] for (name, kind), cty in sorted(places[st].items())]
        out[st.lower()] = {"n": NAMES.get(st, st).replace("~", " "), "c": cs, "p": ps}
    path = os.path.join(HERE, "states", "place_counties.json")
    with open(path, "w") as f:
        f.write("{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, separators=(',', ':'))}" for k, v in out.items()) + "\n}\n")
    print(f"{path}: {len(out)} states, {sum(len(v['p']) for v in out.values())} places, {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main()
