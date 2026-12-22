#!/usr/bin/env python3
"""Chicago's community areas in each ward, for "Find your alderperson" (data/chi/district_towns.json in the shape
NYC's contacts.py writes: [[community area, "", [[ward, percent of the area], ...]], ...]) and each ward's name
(data/chi/district_names.json: {"O": {"1": "Ward 1"}}).

From the City of Chicago's open data portal (data.cityofchicago.org; robots.txt allows it, crawl delay 1): "Boundaries -
Wards (2023-)" (p293-wvbd) and "Boundaries - Community Areas" (igwz-8jzy), GeoJSON, read once (the wards are fixed until
the next redistricting, for the 2027 election: check then). The overlap is measured on a grid of points about 100 m apart
(no geometry library needed); a ward's share under 3% of an area is left out.
Usage: python3 states/chi/wards.py
"""
import json, os, sys, time, urllib.request
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.chi import profile as P

SRC = {"wards": "https://data.cityofchicago.org/resource/p293-wvbd.geojson?$limit=100",
       "areas": "https://data.cityofchicago.org/resource/igwz-8jzy.geojson?$limit=100"}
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


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return polys


def inside(x, y, polys):
    hit = False
    for poly in polys:
        for ring in poly:  # (outer ring and holes: an even-odd count handles both)
            j = len(ring) - 1
            for i in range(len(ring)):
                xi, yi = ring[i][0], ring[i][1]
                xj, yj = ring[j][0], ring[j][1]
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                    hit = not hit
                j = i
    return hit


def bbox(polys):
    xs = [p[0] for poly in polys for ring in poly for p in ring]
    ys = [p[1] for poly in polys for ring in poly for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def main():
    wards = [(int(f["properties"]["ward"]), rings(f["geometry"])) for f in get("wards")["features"]]
    fix = {"Ohare": "O'Hare", "Mckinley Park": "McKinley Park", "Loop": "The Loop"}
    areas = [(fix.get(f["properties"]["community"].title(), f["properties"]["community"].title()), rings(f["geometry"]))
             for f in get("areas")["features"]]
    wb = [(w, p, bbox(p)) for w, p in wards]
    counts = defaultdict(Counter)
    step = 0.0012  # (degrees: about 100 m north-south, 130 m east-west, here)
    for name, polys in areas:
        x0, y0, x1, y1 = bbox(polys)
        y = y0
        while y <= y1:
            x = x0
            while x <= x1:
                if inside(x, y, polys):
                    for w, p, (a, b, c, d) in wb:
                        if a <= x <= c and b <= y <= d and inside(x, y, p):
                            counts[name][w] += 1
                            break
                x += step
            y += step
    rows = []
    for name in sorted(counts, key=str.lower):  # (case aside, as NYC's "DUMBO" taught)
        tot = sum(counts[name].values())
        parts = [[w, round(100 * n / tot)] for w, n in counts[name].most_common() if n / tot >= 0.03]
        rows.append([name, "", parts])
    json.dump(rows, open(os.path.join(P.DATA, "district_towns.json"), "w"), ensure_ascii=False)
    json.dump({P.LOWER: {str(w): f"Ward {w}" for w, _ in sorted(wards)}}, open(os.path.join(P.DATA, "district_names.json"), "w"))
    print(f"{len(rows)} community areas in {len({x[0] for r in rows for x in r[2]})} wards")


if __name__ == "__main__":
    main()
