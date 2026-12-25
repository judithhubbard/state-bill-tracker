#!/usr/bin/env python3
"""Milwaukee's 15 aldermanic districts, for "Find your Alderperson" and the district map (2026-12-25).

Sources, each read once (the districts are fixed until the next redistricting, after the 2030 census: run this again then):
- The districts: the City's "Alder Districts" shapefile, 2024 polygons (the lines the Council adopted in January 2022,
  first elected in April 2024), from data.milwaukee.gov (dataset aldermanic-districts, CC BY; resource
  4b68b244-779e-406f-9d94-7fb85a764496, alderman.zip), saved in data/mke/geo/alderman.zip. It's in Wisconsin State Plane
  South, NAD27 (feet): turned into latitude and longitude here (inverse Lambert conic on Clarke 1866, then NAD27 to WGS84
  with the standard mean shift for the conterminous U.S., dX -8, dY 160, dZ 176 m: good to a few meters). Written as
  data/mke/geo/districts.geojson (tools/district_maps.py draws the members table's map from it).
  (data.milwaukee.gov's robots.txt closes /api/ and asks 10 seconds between requests; its dataset pages answered 403 to
  this site on 2026-12-25, so nothing more is read from it: the file above was downloaded before that.)
- The Census's 2020 blocks in Milwaukee County with their internal points (TIGERweb, Tracts_Blocks layer 2, attributes
  only), saved in data/mke/geo/blocks.json. Wisconsin's wards, and so Milwaukee's districts, are drawn from whole 2020
  blocks, so each block's internal point says its district. The blocks of each census tract, as a table: a tract wholly in
  one district is one entry; a split tract lists its blocks (written into states/mke/profile.js as STATE.blocks, ~9 KB).
  profile.js's lookUp() asks the Census geocoder for an address's block and reads its district from that table, with no
  map in the page. The 2020 population this gives each district (36,600 to 40,200; 577,257 in all, the city's census
  count 577,222) says the outlines were read right.
Usage: python3 states/mke/districts.py
"""
import io, json, math, os, struct, sys, zipfile
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.mke import profile as P

HERE = os.path.dirname(os.path.abspath(__file__))
GEO = os.path.join(P.DATA, "geo")
FT = 0.3048006096012192  # (the U.S. survey foot)


def read_shapefile(zpath, stem):
    """[(record fields, [ring, ...]), ...] from a zipped polygon shapefile; rings in the file's units."""
    z = zipfile.ZipFile(zpath)
    shp, dbf = z.read(stem + ".shp"), z.read(stem + ".dbf")
    n, hl, rl = struct.unpack("<I", dbf[4:8])[0], struct.unpack("<H", dbf[8:10])[0], struct.unpack("<H", dbf[10:12])[0]
    fields = [(dbf[i:i + 11].split(b"\0")[0].decode(), dbf[i + 16]) for i in range(32, hl - 1, 32)]
    recs, off = [], hl
    for _ in range(n):
        rec, p, row = dbf[off + 1:off + rl], 0, {}
        for name, ln in fields:
            row[name] = rec[p:p + ln].decode("latin1").strip()
            p += ln
        recs.append(row)
        off += rl
    shapes, pos = [], 100
    while pos < len(shp):
        _, clen = struct.unpack(">ii", shp[pos:pos + 8])
        body = shp[pos + 8:pos + 8 + clen * 2]
        pos += 8 + clen * 2
        if struct.unpack("<i", body[:4])[0] != 5:
            shapes.append([])
            continue
        nparts, npts = struct.unpack("<ii", body[36:44])
        parts = list(struct.unpack(f"<{nparts}i", body[44:44 + 4 * nparts])) + [npts]
        pts = struct.unpack(f"<{2 * npts}d", body[44 + 4 * nparts:44 + 4 * nparts + 16 * npts])
        shapes.append([[(pts[2 * i], pts[2 * i + 1]) for i in range(parts[k], parts[k + 1])] for k in range(nparts)])
    return list(zip(recs, shapes))


# Wisconsin State Plane South (FIPS 4803), NAD27: Lambert conformal conic on Clarke 1866.
A, INVF = 6378206.4, 294.9786982
E2 = 2 / INVF - 1 / INVF ** 2
E = math.sqrt(E2)
PHI1, PHI2, PHI0, LAM0 = (math.radians(x) for x in (42 + 44 / 60, 44 + 4 / 60, 42.0, -90.0))
FE = 2000000.0 * FT


def _m(p):
    return math.cos(p) / math.sqrt(1 - E2 * math.sin(p) ** 2)


def _t(p):
    s = math.sin(p)
    return math.tan(math.pi / 4 - p / 2) / ((1 - E * s) / (1 + E * s)) ** (E / 2)


N = (math.log(_m(PHI1)) - math.log(_m(PHI2))) / (math.log(_t(PHI1)) - math.log(_t(PHI2)))
F = _m(PHI1) / (N * _t(PHI1) ** N)
RHO0 = A * F * _t(PHI0) ** N


def lcc_inverse(x_ft, y_ft):
    """State plane feet -> (lat, lon) in degrees, NAD27."""
    x, y = x_ft * FT - FE, y_ft * FT
    rho = math.copysign(math.hypot(x, RHO0 - y), N)
    t = (rho / (A * F)) ** (1 / N)
    lam = math.atan2(x, RHO0 - y) / N + LAM0
    phi = math.pi / 2 - 2 * math.atan(t)
    for _ in range(8):
        s = math.sin(phi)
        phi = math.pi / 2 - 2 * math.atan(t * ((1 - E * s) / (1 + E * s)) ** (E / 2))
    return math.degrees(phi), math.degrees(lam)


def nad27_to_wgs84(lat, lon, dx=-8.0, dy=160.0, dz=176.0):
    """A three-parameter shift through earth-centered coordinates (the mean NAD27 CONUS values)."""
    a2, f2 = 6378137.0, 1 / 298.257223563
    e2b = 2 * f2 - f2 ** 2
    p, l = math.radians(lat), math.radians(lon)
    nu = A / math.sqrt(1 - E2 * math.sin(p) ** 2)
    X, Y, Z = nu * math.cos(p) * math.cos(l) + dx, nu * math.cos(p) * math.sin(l) + dy, nu * (1 - E2) * math.sin(p) + dz
    lon2 = math.atan2(Y, X)
    r = math.hypot(X, Y)
    p2 = math.atan2(Z, r * (1 - e2b))
    for _ in range(8):
        nu2 = a2 / math.sqrt(1 - e2b * math.sin(p2) ** 2)
        p2 = math.atan2(Z + e2b * nu2 * math.sin(p2), r)
    return math.degrees(p2), math.degrees(lon2)


def inside(x, y, rings):
    """Even-odd rule over all rings (holes included)."""
    c = False
    for ring in rings:
        j = len(ring) - 1
        for i in range(len(ring)):
            (xi, yi), (xj, yj) = ring[i], ring[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                c = not c
            j = i
    return c


def edge_dist_m(x, y, rings):
    """The shortest distance from a point to any ring's edge, in meters (lon/lat scaled at Milwaukee's latitude)."""
    kx, ky = 111320 * math.cos(math.radians(43.05)), 110950
    best = 1e18
    for ring in rings:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            ax, ay, bx, by, px, py = x1 * kx, y1 * ky, x2 * kx, y2 * ky, x * kx, y * ky
            dx, dy = bx - ax, by - ay
            u = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1)))
            best = min(best, math.hypot(ax + u * dx - px, ay + u * dy - py))
    return best


def main():
    shapes = read_shapefile(os.path.join(GEO, "alderman.zip"), "alderman")
    dists = []
    feats = []
    for rec, rings in shapes:
        d = int(rec["DISTRICT"])
        ll = [[(lambda p: (p[1], p[0]))(nad27_to_wgs84(*lcc_inverse(x, y))) for x, y in ring] for ring in rings]
        dists.append((d, ll, (min(p[0] for r in ll for p in r), min(p[1] for r in ll for p in r),
                              max(p[0] for r in ll for p in r), max(p[1] for r in ll for p in r))))
        feats.append({"type": "Feature", "properties": {"DISTRICT": d},
                      "geometry": {"type": "Polygon", "coordinates": [[[round(x, 6), round(y, 6)] for x, y in r] for r in ll]}})
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(GEO, "districts.geojson"), "w"))
    print(f"{len(feats)} districts; Milwaukee City Hall (43.0418, -87.9097) in district",
          next((d for d, r, _ in dists if inside(-87.9097, 43.0418, r)), None))

    blocks = json.load(open(os.path.join(GEO, "blocks.json")))
    of = {}
    close = []
    for b in blocks:
        x, y = float(b["INTPTLON"]), float(b["INTPTLAT"])
        for d, rings, (a, c, e, f) in dists:
            if a <= x <= e and c <= y <= f and inside(x, y, rings):
                of[b["GEOID"]] = d
                if b.get("POP100") and edge_dist_m(x, y, rings) < 15:
                    close.append((b["GEOID"], d, b["POP100"]))
                break
    # By tract: one district for the whole tract where every block in the city agrees, else each block's.
    tracts = defaultdict(dict)
    for g, d in of.items():
        tracts[g[5:11]][g[11:]] = d
    table = {}
    for tr, bl in sorted(tracts.items()):
        ds = Counter(bl.values())
        if len(ds) == 1:
            table[tr] = next(iter(ds))
        else:
            main_d = ds.most_common(1)[0][0]
            table[tr] = [main_d, {b: d for b, d in sorted(bl.items()) if d != main_d}]
    # (Into profile.js, between its BLOCKS markers: the page has it without another request.)
    out = os.path.join(HERE, "profile.js")
    js = open(out).read()
    blob = json.dumps({"county": "55079", "tracts": table}, separators=(",", ":"))
    i, j = js.index("/*BLOCKS*/") + len("/*BLOCKS*/"), js.index("/*END BLOCKS*/")
    open(out, "w").write(js[:i] + blob + js[j:])
    pop = Counter()
    for b in blocks:
        if b["GEOID"] in of:
            pop[of[b["GEOID"]]] += int(b.get("POP100") or 0)
    print(f"{len(of)} blocks in {len(table)} tracts ({sum(1 for v in table.values() if isinstance(v, list))} split); "
          f"{len(blob)} bytes in profile.js; 2020 population by district: {dict(sorted(pop.items()))}; "
          f"{len(close)} peopled blocks' internal points within 15 m of a district line: {close[:8]}")


if __name__ == "__main__":
    main()
