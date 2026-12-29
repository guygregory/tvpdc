"""Audit the existing map without writing to the drawing registration or 3D assets.

Running this step needs the private plan archive, the fixed campus inputs, SciPy
and GDAL's command-line utilities. Run with --fetch once for the EA surface tile.
The output contains diagnostics, never a correction to the British National Grid.
"""

import argparse
import hashlib
import importlib
import itertools
import json
import re
import subprocess
import sys
from urllib.request import urlopen

import numpy as np
import pymupdf as pdf
import shapely as sh
from drawings import (
    CATALOGUE,
    CONSTRUCTION,
    DATA,
    ORIGIN,
    PLANS,
    ROOT,
    Sheet,
    colour,
    verified,
)
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from shapely.affinity import translate
from shapely.geometry import shape

sys.path.insert(0, str(CONSTRUCTION))
campus = importlib.import_module("sitegrid")

OUT = ROOT / "alignment"
TILE = ROOT / ".work" / "alignment" / "dsm.tif"
WCS = (
    "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-surface-model-last-return-dsm-1m/"
    "wcs?service=WCS&version=2.0.1&request=GetCoverage&coverageId="
    "9ba4d5ac-d596-445a-9056-dae3ddec0178__Lidar_Composite_Elevation_LZ_DSM_1m"
    "&subset=E(474440,474960)&subset=N(173940,174440)&format=image/tiff"
)
TILE_HASH = "3d9eaab7c23554580f73ee722777262423dc95c661835b1d01a4954d375f5579"
SOURCE = DATA / "site.geojson"
Z0 = 42.0


def read_surface(fetch):
    if fetch and not TILE.exists():
        TILE.parent.mkdir(exist_ok=True, parents=True)
        with urlopen(WCS, timeout=90) as resp:
            payload = resp.read()
        if hashlib.sha256(payload).hexdigest() != TILE_HASH:
            raise ValueError("Surface product changed. Check the revision before comparing it.")
        TILE.write_bytes(payload)
    if not TILE.exists():
        raise FileNotFoundError("Run registration.py --fetch for the pinned EA DSM tile.")
    if hashlib.sha256(TILE.read_bytes()).hexdigest() != TILE_HASH:
        raise ValueError("Unexpected DSM tile. Check the source revision.")
    info = json.loads(subprocess.check_output(["gdalinfo", "-json", TILE]))
    assert info["size"] == [520, 500] and info["geoTransform"] == [474440, 1, 0, 174440, 0, -1]
    assert 'ID["EPSG",27700]' in info["coordinateSystem"]["wkt"]
    raw = subprocess.check_output(["gdal_translate", "-q", "-of", "XYZ", TILE, "/vsistdout/"])
    x, y, z = np.fromstring(raw, dtype=float, sep=" ").reshape(500, 520, 3).transpose(2, 0, 1)
    x -= ORIGIN[0]
    y -= ORIGIN[1]
    assert np.min(z) > 0 and np.max(z) < 150
    # The DSM is cell-centred, the terrain snapshot is sampled at grid nodes.
    dtm = np.load(CONSTRUCTION / "Data/relief.npz")["site"] / 100
    return z - map_coordinates(dtm, [y + 360, x + 405], order=1)


def rooftop(above, poly, number):
    """Sample the two long edges of B3 across a band, avoiding corners.

    A 9 m crossing on a composite DSM indicates a change from low to high
    returns. It is a rough roof check, sensitive to canopies and overhangs.
    """
    shell = sh.orient_polygons(poly).exterior
    ring = np.array(shell.coords)
    edges = {}
    if number == 3:
        for a, b in itertools.pairwise(ring):
            direction = b - a
            length = np.linalg.norm(direction)
            if length < 40:
                continue
            normal = np.array([direction[1], -direction[0]]) / length
            assert normal[0] < 0
            # 1 m nominal spacing along the middle 70%, interpolate across the roof edge.
            run = np.linspace(0.15, 0.85, 1 + round(0.7 * length))
            w = np.linspace(-6, 6, 121)
            q = a + run[:, None, None] * direction + w[None, :, None] * normal
            profile = map_coordinates(above, [239.5 - q[:, :, 1], 259.5 + q[:, :, 0]], order=1)
            changes = []
            for h in [7, 9, 11]:
                # Nearest descending crossing to the model edge. Reject obscured transects.
                crossing = (profile[:, :-1] >= h) & (profile[:, 1:] < h)
                ds = [w[:-1][c] for c in crossing if c.any()]
                delta = [min(d + 0.05, key=abs) for d in ds]
                assert len(delta) > 0.65 * len(run)
                changes.append([round(float(np.median(delta)), 1), len(delta)])
            edges["NW" if normal[1] > 0 else "SW"] = {
                "medianM": changes[1][0],
                "sampled": len(run),
                "crossings": changes,
                "mid": np.round((a + b) / 2, 2).tolist(),
            }
    # One-metre cells aggregated into height classes for the screen and print diagram.
    x0, y0, x1, y1 = np.rint(poly.bounds).astype(int) + [-12, -9, 12, 9]
    band = above[240 - y1 : 240 - y0, 260 + x0 : 260 + x1]
    return {
        "bounds": [int(x) for x in (x0, y0, x1, y1)],
        "cells": np.digitize(band, [3, 7, 11, 15, 19]).astype("uint8").tolist(),
        "edges": edges,
    }


def topo_comparison(block, row):
    """Compare common background lines, independent of the red-line fit.

    This PDF has rotated text labels but no continuous coordinate grid strokes.
    Estimate its origin and scale from repeated label centres. These can carry
    a systematic offset. Do not assume an independently surveyed second site.
    """
    with pdf.open(verified(row)) as doc:
        page = doc[84]
        assert page.rotation == 0 and "TOPO TVDC" in page.get_text()
        words = page.get_text("words")
        lines = np.array(
            [
                s[1:]
                for item in page.get_cdrawings()
                if item["type"] == "s" and colour(item) == "989898"
                for s in item["items"]
                if s[0] == "l"
            ]
        )
    fits, counts = [], []
    for axis, suffix in enumerate(("E", "N")):
        labels = [
            (int(w[4][:-1]) - ORIGIN[axis], (w[axis] + w[axis + 2]) / 2)
            for w in words
            if re.fullmatch(r"\d{6}" + suffix, w[4])
        ]
        x, y = np.array(labels).T
        slope, offset = np.polyfit(x, y, 1)
        keep = np.abs(slope * x + offset - y) < 1.0  # PDF points
        fits.append(np.polyfit(x[keep], y[keep], 1))
        counts.append([int(keep.sum()), len(x)])
    slope, offset = np.array(fits).T
    assert np.allclose(slope, [5.669, -5.669], atol=0.002)
    lines = (lines - offset) / slope

    raw = block.strokes("aaaaaa") * block.scale + block.offset
    existing = np.stack([raw.real, raw.imag], axis=-1)
    existing = existing[np.linalg.norm(existing[:, 0] - existing[:, 1], axis=1) > 5]
    # Match unoriented endpoints one-to-one, rejecting dissimilar vectors.
    both = np.concatenate((lines, lines[:, ::-1]))
    distance, ids = cKDTree(both.reshape(-1, 4)).query(existing.reshape(-1, 4))
    used, matches = set(), []
    for i in np.argsort(distance):
        index = ids[i] % len(lines)
        delta = existing[i] - both[ids[i]]
        if index in used or np.max(np.linalg.norm(delta, axis=1)) >= 1.1:
            continue
        if np.linalg.norm(delta[0] - delta[1]) >= 0.10:
            continue
        used.add(index)
        matches.append([*existing[i].mean(axis=0), *delta.mean(axis=0)])
    a = np.array(matches)
    assert len(a) > 220 and np.all(np.ptp(a[:, :2], axis=0) > 260)
    magnitude = np.linalg.norm(a[:, 2:], axis=1)
    return {
        "labels": counts,
        "fit": np.round(fits, 6).tolist(),
        "medianVectorM": np.round(np.median(a[:, 2:], axis=0), 3).tolist(),
        "p10MedianP90M": np.round(np.percentile(magnitude, [10, 50, 90]), 3).tolist(),
        "matches": np.round(a, 3).tolist(),
    }


def centre(poly):
    return np.array(poly.centroid.coords[0])


def overlap(a, b):
    return round((a & b).area / (a | b).area, 4)


def update(fetch):
    raw = json.loads(SOURCE.read_bytes())
    meta = raw["metadata"]
    assert meta["origin"] == [*ORIGIN, Z0] and raw["crs"]["properties"]["name"].endswith("::27700")
    by_id = {f["id"]: f for f in raw["features"]}
    shapes = {k: translate(shape(f["geometry"]), *-ORIGIN) for k, f in by_id.items()}
    for key in [
        "EX-0000",
        "EX-0001",
        "DM-0000",
        "PP-0001",
        "PP-0002",
        "PP-0003",
        "PP-0300",
        "IP-0001",
        "IP-0002",
    ]:
        assert meta["sources"][key]["sha256"] == PLANS[key]["sha256"]
        verified(PLANS[key])
    tree = next(r for r in CATALOGUE if r["id"].endswith("B30F"))
    assert tree["sha256"] == meta["sources"]["TREES"]["sha256"]
    block = Sheet("EX-0001", Sheet("EX-0000").reference)
    topo = topo_comparison(block, tree)
    surface = read_surface(fetch)
    for n in range(1, 6):
        # The construction footprints must still match the archived viewer export.
        assert campus.foot[n].hausdorff_distance(shapes[f"campus-b{n}"]) < 0.01

    results = []
    shift = centre(shapes["campus-b3"]) - centre(shapes["demolition-b3"])
    for n, index in enumerate([7, 11, 15, 3], 1):
        model = shapes[f"campus-b{n}"]
        # Fill 3 includes a clipped portion of B5. Only the B4 component is comparable.
        existing = max(sh.get_parts(block.fill(index, "808080")), key=lambda g: g.area)
        plan = shapes[f"demolition-b{n}"] if n < 4 else existing
        if n < 4:
            assert np.linalg.norm(centre(plan) - centre(existing)) < 0.05
        delta = centre(plan) - centre(model)
        shifted = translate(plan, *shift)
        results.append(
            {
                "number": n,
                "drawing": "DM-0000" if n < 4 else "EX-0001",
                "deltaM": np.round(delta, 3).tolist(),
                "offsetM": round(float(np.linalg.norm(delta)), 3),
                "centreM": np.round(centre(plan), 3).tolist(),
                "modelM": np.round(centre(model), 3).tolist(),
                "existingDeltaM": round(float(np.linalg.norm(centre(plan) - centre(existing))), 3)
                if n < 4
                else None,
                "overlap": overlap(plan, model),
                "ifMovedM": round(float(np.linalg.norm(delta + shift)), 3),
                "ifMovedOverlap": overlap(shifted, model),
                "block": np.round(sh.get_coordinates(existing.exterior), 3).tolist(),
                "roof": rooftop(surface, model, n),
            }
        )

    road = sh.LineString(campus.way(424202597))
    accesses = []
    for key, part in [("main", "drive"), ("second", "service")]:
        p = shapes["access-" + key]
        accesses.append(
            {
                "name": key,
                "bng": np.round(centre(p) + ORIGIN, 2).tolist(),
                "roadDistanceM": round(p.distance(road), 2),
                "ipGapM": [round(p.distance(shapes[f"kv{k}-{part}"]), 2) for k in [33, 132]],
                "terrainAOD": round(float(campus.ground(p.x, p.y)) + Z0, 2),
            }
        )
    # Audit both published ground datums and every vertical conversion.
    bands = {}
    for key in ("main", "sub"):
        g = shapes["grade-" + key]
        p = by_id["grade-" + key]["properties"]
        assert p["groundAOD"] - Z0 == p["groundLocal"]
        y, x = np.mgrid[-240:80, -170:180]
        test = sh.contains_xy(g, x, y)
        heights = campus.grids()["site"][y[test] + 360, x[test] + 405].astype(float) + Z0
        bands[key] = np.round(np.percentile(heights, [0, 10, 50, 90, 100]), 2).tolist()
    for f in raw["features"]:
        p = f["properties"]
        if "relativeM" not in p:
            continue
        if p["groundAOD"] is None:
            assert p["key"] in ("lodge", "pressure") and p["topAOD"] is None and p["topLocal"] is None
            continue
        assert p["topAOD"] == p["groundAOD"] + p["relativeM"] == p["topLocal"] + Z0
        ground = "sub" if p["key"] == "sub" else "main"
        assert p["groundAOD"] == by_id["grade-" + ground]["properties"]["groundAOD"]
    edges = []
    for key, p in shapes.items():
        if not key.startswith("edge-"):
            continue
        grade = by_id[key]["properties"]["existingAOD"]
        edges.append({"id": key, "level": grade, "terrain": round(float(campus.ground(p.x, p.y)) + Z0, 2)})
    audit = {
        "reference": meta["origin"],
        "overlaySha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "baselineRevision": meta["sources"]["MODEL"]["revision"],
        "exBlock": block.check,
        "topography": topo,
        "buildings": results,
        "sensitivityShiftM": np.round(shift, 3).tolist(),
        "surface": {"wcs": WCS, "sha256": TILE_HASH, "pixelM": 1, "classesM": [3, 7, 11, 15, 19]},
        "access": accesses,
        "terrainBandsAOD": bands,
        "labelChecks": edges,
    }
    OUT.mkdir(exist_ok=True)
    (OUT / "registration.json").write_text(json.dumps(audit, separators=(",", ":"), allow_nan=False) + "\n")
    print("Matched lines", len(topo["matches"]), topo["medianVectorM"], topo["p10MedianP90M"])
    print("Building 3", results[2]["roof"]["edges"])
    print("Before / after diagnostic shift", [(a["offsetM"], a["ifMovedM"]) for a in results])
    print("Ground", bands, accesses)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download the pinned DSM from the EA")
    update(parser.parse_args().fetch)
