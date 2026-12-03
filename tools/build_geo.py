#!/usr/bin/env python3
"""Builds geo.json (offline province/district lookup) from geoBoundaries TUR ADM1/ADM2 (OSM, ODbL).

Usage: python tools/build_geo.py adm1.geojson adm2.geojson geo.json
Outer rings only, Douglas-Peucker simplified, 3-decimal coordinates. At lookup time the
smallest polygon containing the point wins, which handles districts enclosed by another.
"""
import json, sys

TOL = 0.0025  # degrees, ~250 m

def dp(pts, tol):
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop(); (x1, y1), (x2, y2) = pts[a], pts[b]; dx, dy = x2 - x1, y2 - y1; L = (dx * dx + dy * dy) or 1e-18
        best, idx = 0, -1
        for i in range(a + 1, b):
            x, y = pts[i]; t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / L)); px, py = x1 + t * dx - x, y1 + t * dy - y
            d = px * px + py * py
            if d > best: best, idx = d, i
        if idx >= 0 and best > tol * tol: keep[idx] = True; stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]

def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    out = []
    for poly in polys:
        r = dp(poly[0], TOL)
        if len(r) >= 4:
            flat = []
            for x, y in r: flat += [round(x, 3), round(y, 3)]
            out.append(flat)
    return out

def build(path):
    fc = json.load(open(path, encoding="utf-8"))
    return [[f["properties"]["shapeName"], rings(f["geometry"])] for f in fc["features"]]

if __name__ == "__main__":
    a1, a2, out = sys.argv[1:4]
    data = {"attribution": "© OpenStreetMap contributors (ODbL), via geoBoundaries", "p": build(a1), "d": build(a2)}
    json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
