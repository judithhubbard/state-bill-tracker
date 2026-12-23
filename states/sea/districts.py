#!/usr/bin/env python3
"""Seattle's neighborhoods in each council district, for "Find your Councilmember" (data/sea/district_towns.json in the
shape New York City's and Chicago's are: [[neighborhood, "", [[district, percent of the neighborhood], ...]], ...]).

From the City of Seattle's GIS services on ArcGIS Online (services.arcgis.com/ZOyb2t4B0UYuYNYH, no robots.txt; the same
service profile.js's lookUp() asks for an address's district): "Seattle City Council District 2024" (the districts drawn
in 2022, first elected in 2023) and the city's 53 Community Reporting Areas (the neighborhoods the city reports by, in
"neighborhood_map_layers"), GeoJSON, read once (the districts are fixed until the next redistricting, after the 2030
census: check then). The overlap is measured on a grid of points about 100 m apart, as Chicago's wards.py; a district's
share under 3% of a neighborhood is left out. The district names (district_names.json) are written by contacts.py from
the Council's members page.
Usage: python3 states/sea/districts.py
"""
import json, os, sys, time, urllib.parse, urllib.request
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.sea import profile as P
from states.chi.wards import rings, inside, bbox

SVC = "https://services.arcgis.com/ZOyb2t4B0UYuYNYH/arcgis/rest/services/"
SRC = {"districts": SVC + "Seattle_City_Council_Districts/FeatureServer/0/query?" + urllib.parse.urlencode(
           {"where": "1=1", "outFields": "C_DISTRICT", "outSR": 4326, "f": "geojson"}),
       "areas": SVC + "neighborhood_map_layers/FeatureServer/0/query?" + urllib.parse.urlencode(
           {"where": "NEIGH_SUB_TYPE LIKE 'Coummunity Reporting Area%'", "outFields": "NEIGH_NAME", "outSR": 4326, "f": "geojson"})}
FOLDER = os.path.join(P.DATA, "geo")


def get(name):
    path = os.path.join(FOLDER, f"{name}.geojson")
    if not os.path.exists(path):
        os.makedirs(FOLDER, exist_ok=True)
        req = urllib.request.Request(SRC[name], headers={"User-Agent": "statebilltracker.org"})
        with urllib.request.urlopen(req, timeout=120) as r:
            open(path, "wb").write(r.read())
        time.sleep(1)
    return json.load(open(path))


def main():
    dists = [(int(f["properties"]["C_DISTRICT"]), rings(f["geometry"])) for f in get("districts")["features"]]
    areas = [(f["properties"]["NEIGH_NAME"].strip(), rings(f["geometry"])) for f in get("areas")["features"]]
    db = [(d, p, bbox(p)) for d, p in dists]
    counts = defaultdict(Counter)
    step = 0.0010  # (degrees: about 110 m north-south, 75 m east-west, here)
    for name, polys in areas:
        x0, y0, x1, y1 = bbox(polys)
        y = y0
        while y <= y1:
            x = x0
            while x <= x1:
                if inside(x, y, polys):
                    for d, p, (a, b, c, e) in db:
                        if a <= x <= c and b <= y <= e and inside(x, y, p):
                            counts[name][d] += 1
                            break
                x += step
            y += step
    rows = []
    for name in sorted(counts, key=str.lower):
        tot = sum(counts[name].values())
        parts = [[d, round(100 * n / tot)] for d, n in counts[name].most_common() if n / tot >= 0.03]
        rows.append([name, "", parts])
    json.dump(rows, open(os.path.join(P.DATA, "district_towns.json"), "w"), ensure_ascii=False)
    print(f"{len(rows)} neighborhoods in {len({x[0] for r in rows for x in r[2]})} districts")


if __name__ == "__main__":
    main()
