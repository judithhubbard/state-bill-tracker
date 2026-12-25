#!/usr/bin/env python3
"""Each chamber's districts as a small map (the owner, 2026-12-24: "Is there a map?", then "What about district maps on
legislator pages", "What about state district maps?"): every district's outline, simplified, as SVG paths in
states/<st>/district_map_<house>.json, keyed by the district as the members list names it (seats.json's keys).
build_data.py copies them to the page's data/ and lists them in DATA.distMaps; tracker.html draws them beside the
members table and on each member's page (distSvg()). Made once, by hand, since district lines change once a decade;
run it again after a redistricting.

Cities, from the outlines each publishes (data/<city>/geo/, not in git):
  Seattle: data/sea/geo/districts.geojson (the City's GIS, states/sea/districts.py), C_DISTRICT.
  New York City: data/nyc/geo/districts.geojson (NYC Open Data 872g-cjhh, Council districts clipped to the shoreline).
  Chicago: data/chi/geo/wards.geojson (data.cityofchicago.org p293-wvbd, states/chi/wards.py).
  DC: data/dc/geo/wards.geojson (DC GIS, Wards from 2022, CC BY 4.0: maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/
  Administrative_Other_Boundaries_WebMercator/MapServer/53/query?where=1%3D1&outFields=WARD,NAME&outSR=4326&f=geojson).
Congress (--congress): the Census's 119th Congress districts and its state outlines (cb_2024_us_cd119_500k, cb_2024_us_
  state_500k), Alaska and Hawaii moved beside the lower 48 (usa()).
States, from the Census Bureau's cartographic boundary files for 2024 (www2.census.gov/geo/tiger/GENZ2024/shp/
cb_2024_us_sldu_500k.zip and cb_2024_us_sldl_500k.zip, unzipped into CENSUS_DIR/sldu and CENSUS_DIR/sldl; read with
pyshp), matched to the live site's data/seats.json: by number, else by the district's name where the members list names
them ("2nd Middlesex", "Chittenden-2", "Grafton 11", "45B"), and a district the Census splits into parts (Maryland's 1A,
1B) as one. A chamber where any seat has no outline is left out and said (a state that redrew its lines since 2024).

Usage: python3 tools/district_maps.py sea nyc chi
       CENSUS_DIR=... PYTHONPATH=<pyshp> python3 tools/district_maps.py --states [wy ny ...]
"""
import json, math, os, re, sys, urllib.request
from collections import defaultdict

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CITIES = {"sea": ("districts.geojson", "C_DISTRICT", "C"), "nyc": ("districts.geojson", "coundist", "I"),
          "chi": ("wards.geojson", "ward", "O"), "mke": ("districts.geojson", "DISTRICT", "F"), "dc": ("wards.geojson", "WARD", "B")}
BOX = 600       # the longer side, in the map's units
TOL = 0.9       # simplification, in those units (about a pixel at full size)
MIN_AREA = 12   # pieces smaller than this (islets) are left out, unless a district has nothing bigger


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


def albers(lon, lat, lon0=-96, lat0=37.5, p1=29.5, p2=45.5):
    """Albers equal-area conic, in radians of the earth (x east, y north)."""
    r = math.radians
    n = (math.sin(r(p1)) + math.sin(r(p2))) / 2
    C = math.cos(r(p1)) ** 2 + 2 * n * math.sin(r(p1))
    rho = lambda la: math.sqrt(max(C - 2 * n * math.sin(r(la)), 0)) / n
    th = n * r(lon - lon0)
    return rho(lat) * math.sin(th), rho(lat0) - rho(lat) * math.cos(th)


def usa(lon, lat):
    """The 50 states and DC as on most U.S. maps: Alaska shrunk and Hawaii moved, both beside the lower 48's southwest."""
    if lat > 50 and lon < -129:  # Alaska
        x, y = albers(lon, lat, -154, 50, 55, 65)
        return x * 0.35 - 0.228, y * 0.35 - 0.235
    if lat < 24 and lon < -150:  # Hawaii
        x, y = albers(lon, lat, -157, 20, 8, 18)
        return x - 0.1, y - 0.2
    return albers(lon, lat)


def draw(shapes, proj=None):
    """{key: [ring, ...]} in lon/lat (outer rings and holes alike) -> {"w", "h", "d": {key: path}, "c": {key: [x, y]}}.
    proj: (lon, lat) -> (x, y north), else lon/lat scaled at the middle latitude."""
    allpts = [p for rings in shapes.values() for r in rings for p in r]
    if not proj:
        k = math.cos(math.radians(sum(p[1] for p in allpts) / len(allpts)))
        proj = lambda x, y: (x * k, y)
    shapes = {key: [[proj(x, y) for x, y in r] for r in rings] for key, rings in shapes.items()}
    xs, ys = [p[0] for rings in shapes.values() for r in rings for p in r], [-p[1] for rings in shapes.values() for r in rings for p in r]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    s = BOX / max(w, h)
    out, cent = {}, {}
    for key, rings in shapes.items():
        parts, big, bigA = [], None, 0
        proj = [[((x - x0) * s, (-y - y0) * s) for x, y in r] for r in rings]
        top = max((area(p) for p in proj), default=0)
        # (A small district keeps more of its shape, for the close-up on its member's page: tracker.html's distBox().)
        allp = [p for r in proj for p in r] or [(0, 0)]
        dim = max(max(p[0] for p in allp) - min(p[0] for p in allp), max(p[1] for p in allp) - min(p[1] for p in allp))
        tol = min(TOL, max(dim / 30, 0.08))
        for pts in proj:
            a = area(pts)
            if a < MIN_AREA and a < top and a < (dim * dim) / 50:
                continue
            if a > bigA:
                big, bigA = pts, a
            pts = simplify(pts, tol)
            if len(pts) >= 4 or (len(pts) >= 3 and a == top):
                f = 2 if tol < 0.3 else 1
                parts.append("M" + "L".join(f"{x:.{f}f},{y:.{f}f}" for x, y in pts) + "Z")
        out[key] = "".join(parts)
        if big:  # (the label's place: the largest piece's centroid)
            A = cx = cy = 0
            for (x1, y1), (x2, y2) in zip(big, big[1:] + big[:1]):
                c = x1 * y2 - x2 * y1
                A += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
            cent[key] = [round(cx / (3 * A), 1), round(cy / (3 * A), 1)] if A else [round(big[0][0], 1), round(big[0][1], 1)]
    order = sorted(out, key=lambda x: (int(re.sub(r"\D", "", x) or 0), x))
    return {"w": round(w * s), "h": round(h * s), "d": {x: out[x] for x in order}, "c": cent}


# The last year a map's lines hold, where they're known to change (the owner, 2026-12-24): build_data.py's dist_maps()
# leaves a map out of a session after it, so a redrawn chamber shows no map until it's drawn again, not a wrong one.
# Update it with the map (notes/todo.md, "District maps in January 2027").
UNTIL = {("us", "H"): 2026,  # (Congress's 120th districts: Texas, California, Missouri, North Carolina, Ohio, Utah redrew)
         ("mi", "S"): 2026}  # (Detroit-area Senate districts redrawn, first used in the 2026 election)


def save(st, house, res):
    if (st, house) in UNTIL:
        res["until"] = UNTIL[(st, house)]
    path = os.path.join(HERE, "states", st, f"district_map_{house}.json")
    json.dump(res, open(path, "w"), separators=(",", ":"))
    print(st, house, len(res["d"]), "districts", f"{res['w']}x{res['h']}", os.path.getsize(path), "bytes")


def city(c):
    name, key, house = CITIES[c]
    feats = json.load(open(os.path.join(HERE, "data", c, "geo", name)))["features"]
    shapes = defaultdict(list)
    for f in feats:
        g = f["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            shapes[str(int(float(f["properties"][key])))] += poly
    save(c, house, draw(shapes))


def norm(x):
    """A district's name in a form both sides share: "State Senate District 05" and "5" -> "5"; "Belknap 01" ->
    "belknap 1"; "Third Middlesex" and "3rd Middlesex" stay apart (Massachusetts's Senate spells them out both ways)."""
    x = re.sub(r"\s+", " ", str(x).strip().lower())
    x = re.sub(r"^(state )?(senate|house|assembly|legislative|representative)? ?district ", "", x)
    x = re.sub(r"\b(north|south) (east|west)\b", r"\1\2", x)  # (Vermont's "Chittenden Southeast", Census's "South East")
    return re.sub(r"\b0+(\d)", r"\1", x)


def census(kind):
    import shapefile  # pyshp
    import glob
    r = shapefile.Reader(glob.glob(os.path.join(os.environ["CENSUS_DIR"], kind, "*.shp"))[0])
    flds = [f[0] for f in r.fields[1:]]
    by = defaultdict(dict)
    for sr in r.iterShapeRecords():
        d = dict(zip(flds, sr.record))
        if not sr.shape.points or "not defined" in str(d["NAME"]).lower():
            continue
        pts, parts = sr.shape.points, list(sr.shape.parts) + [len(sr.shape.points)]
        rings = [pts[a:b] for a, b in zip(parts, parts[1:])]
        if d["STUSPS"] == "AK":  # (the Aleutians cross 180°: one side of it)
            rings = [[(x - 360 if x > 0 else x, y) for x, y in r] for r in rings]
        by[d["STUSPS"]][norm(d["NAME"])] = rings
    return by


def states(only):
    cen = {"S": census("sldu"), "L": census("sldl")}
    for st in only:
        req = urllib.request.Request(f"https://statebilltracker.org/{st}/data/seats.json", headers={"User-Agent": "statebilltracker.org"})
        seats = json.loads(urllib.request.urlopen(req, timeout=60).read())
        names = seats.get("n") or {}
        for h, ds in seats["m"].items():
            pool = cen["S" if (h == "S" or st == "ne") else "L"].get(st.upper(), {})
            shapes, missing = {}, []
            for key in ds:
                nm = (names.get(h) or {}).get(key)
                found = [n for n in ([norm(key)] + ([norm(nm)] if nm else [])) if n in pool]
                if found:
                    shapes[key] = pool[found[0]]
                    continue
                parts = [n for n in pool if re.fullmatch(re.escape(norm(key)) + r"[a-z]", n)]
                if parts:  # (Maryland's 1A, 1B, 1C as District 1)
                    shapes[key] = [r for n in parts for r in pool[n]]
                    continue
                missing.append(key)
            if missing and not (st == "nh" and h == "H" and len(missing) < 60):
                print(st, h, "LEFT OUT:", len(missing), "seats with no outline, e.g.", missing[:8])
                continue
            if missing:  # (New Hampshire's floterial seats overlap the base districts: drawn without them)
                print(st, h, "without its", len(missing), "floterial seats")
            # (A vacant seat's district is still drawn, under the Census's name for it, so the map has no hole.)
            used = {id(r) for rings in shapes.values() for r in rings}
            for n, rings in pool.items():
                if rings and id(rings[0]) not in used:
                    shapes[f"_{n}"] = rings
            save(st, h, draw(shapes))


def congress():
    """Congress (/us/): the House by district (seats.json's key: the state's code times 100 plus the district, 0 for one
    at large or a delegate), the Senate by state (the state's code); the 50 states and DC, without the territories."""
    import shapefile, glob
    def read(kind):
        r = shapefile.Reader(glob.glob(os.path.join(os.environ["CENSUS_DIR"], kind, "*.shp"))[0])
        flds = [f[0] for f in r.fields[1:]]
        for sr in r.iterShapeRecords():
            d = dict(zip(flds, sr.record))
            if int(d["STATEFP"]) > 56 or not sr.shape.points:
                continue
            pts, parts = sr.shape.points, list(sr.shape.parts) + [len(sr.shape.points)]
            rings = [pts[a:b] for a, b in zip(parts, parts[1:])]
            if d["STATEFP"] == "02":
                rings = [[(x - 360 if x > 0 else x, y) for x, y in rg] for rg in rings]
            if d["STATEFP"] == "15":  # (Hawaii without its uninhabited northwestern islands, past Kauai and Niihau)
                rings = [rg for rg in rings if min(x for x, _ in rg) > -161]
            yield d, rings
    house = {}
    for d, rings in read("cd119"):
        cd = d["CD119FP"]
        house[str(int(d["STATEFP"]) * 100 + (0 if cd in ("00", "98") else int(cd)))] = rings
    save("us", "H", draw(house, usa))
    senate = {str(int(d["STATEFP"])): rings for d, rings in read("state") if d["STATEFP"] != "11"}
    save("us", "S", draw(senate, usa))


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--congress":
        congress()
    elif args and args[0] == "--states":
        states(args[1:] or sorted(json.load(urllib.request.urlopen(urllib.request.Request(
            "https://statebilltracker.org/status.json", headers={"User-Agent": "statebilltracker.org"})))))
    else:
        for c in args or CITIES:
            city(c)
