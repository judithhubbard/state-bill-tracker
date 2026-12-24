#!/usr/bin/env python3
"""A city's districts as a small map for its members box (the owner, 2026-12-24: "Is there a map?"): each district's
outline, simplified, as SVG paths in states/<city>/district_map.json, which build_data.py copies to the page's data/ and
tracker.html draws beside the members table (distMap()). Made once, by hand, from the outlines the city publishes (data/
<city>/geo/, not in git), since district lines change once a decade; run it again after a redistricting.

  Seattle: data/sea/geo/districts.geojson (the City's GIS, states/sea/districts.py), C_DISTRICT.
  New York City: data/nyc/geo/districts.geojson (NYC Open Data 872g-cjhh, City Council Districts clipped to the
    shoreline), coundist.
  Chicago: data/chi/geo/wards.geojson (data.cityofchicago.org p293-wvbd, states/chi/wards.py), ward.

Usage: python3 tools/district_maps.py [sea nyc chi]
"""
import json, math, os, sys

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CITIES = {"sea": ("districts.geojson", "C_DISTRICT"), "nyc": ("districts.geojson", "coundist"), "chi": ("wards.geojson", "ward")}
BOX = 600       # the longer side, in the map's units
TOL = 0.9       # simplification, in those units (about a pixel at full size)
MIN_AREA = 12   # rings smaller than this (islets) are left out


def polys(g):
    return [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]


def simplify(pts, tol):
    """Douglas-Peucker on a closed ring."""
    if len(pts) < 5:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1e-9
        best, at = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / n if (dx or dy) else math.hypot(x - x1, y - y1)
            if d > best:
                best, at = d, i
        if at is not None and best > tol:
            keep[at] = True
            stack += [(a, at), (at, b)]
    return [p for p, k in zip(pts, keep) if k]


def area(r):
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]))) / 2


def build(city):
    name, key = CITIES[city]
    feats = json.load(open(os.path.join(HERE, "data", city, "geo", name)))["features"]
    allpts = [p for f in feats for poly in polys(f["geometry"]) for ring in poly for p in ring]
    lat0 = sum(p[1] for p in allpts) / len(allpts)
    k = math.cos(math.radians(lat0))
    xs, ys = [p[0] * k for p in allpts], [-p[1] for p in allpts]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    s = BOX / max(w, h)
    W, H = round(w * s), round(h * s)
    out, cent = {}, {}
    for f in feats:
        num = str(int(float(f["properties"][key])))
        parts, big, bigA = [], None, 0
        for poly in polys(f["geometry"]):
            for j, ring in enumerate(poly):
                pts = [((x * k - x0) * s, (-y - y0) * s) for x, y in ring]
                a = area(pts)
                if a < MIN_AREA:
                    continue
                if j == 0 and a > bigA:
                    big, bigA = pts, a
                pts = simplify(pts, TOL)
                if len(pts) >= 4:
                    parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
        out[num] = "".join(parts)
        if big:  # (the label's place: the largest piece's centroid)
            A = cx = cy = 0
            for (x1, y1), (x2, y2) in zip(big, big[1:] + big[:1]):
                c = x1 * y2 - x2 * y1
                A += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
            cent[num] = [round(cx / (3 * A), 1), round(cy / (3 * A), 1)] if A else [round(big[0][0], 1), round(big[0][1], 1)]
    res = {"w": W, "h": H, "d": dict(sorted(out.items(), key=lambda x: int(x[0]))), "c": cent}
    path = os.path.join(HERE, "states", city, "district_map.json")
    json.dump(res, open(path, "w"), separators=(",", ":"))
    print(city, len(out), "districts", f"{W}x{H}", os.path.getsize(path), "bytes")


for c in sys.argv[1:] or CITIES:
    build(c)
