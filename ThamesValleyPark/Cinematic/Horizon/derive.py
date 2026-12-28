"""Derive the background meshes used for the v1.1.0 aerial shots.

Run from a work directory with space for the OS and OSM source downloads.
See README.md for the source editions, attribution and reconstruction steps.
Units are metres from 474700 E, 174200 N, 42 m ODN in the British National Grid.
"""

from pathlib import Path
import hashlib
import io
import json
import math
import zipfile

import requests
import osmium
import pyproj
import numpy as np
import shapely
import rasterio.features as rf
from rasterio.transform import from_origin
from scipy.ndimage import map_coordinates, maximum_filter

rng = np.random.default_rng(747174)
target = Path("district")
target.mkdir(exist_ok=True)
info = {}


def fetch(name, url):
    p = Path(name)
    if not p.is_file():
        r = requests.get(
            url,
            timeout=210,
            headers={
                "User-Agent": "Thames Valley Park / independent 3D study / github.com/guygregory/tvp-astra"
            },
        )
        r.raise_for_status()
        p.write_bytes(r.content)
    info[name] = {"source": url, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    if info[name]["sha256"] != expected[name]["sha256"]:
        print("The local edition of", name, "differs from the edition used in v1.1.0.")
    return p


expected = json.loads(Path(__file__).with_name("sources.json").read_text())
terrain = "https://api.os.uk/downloads/v1/products/Terrain50/downloads?area=GB&format=ASCII+Grid+and+GML+%28Grid%29&redirect"
archive = zipfile.ZipFile(fetch("os50.zip", terrain))
area = np.zeros((400, 600), "f4")
for a in range(6, 9):
    for b in (6, 7):
        key = f"su{a}{b}"
        part = next(
            n
            for n in archive.namelist()
            if ("/" + key + "_") in n.lower() and n.endswith(".zip")
        )
        zf = zipfile.ZipFile(io.BytesIO(archive.read(part)))
        data = zf.read(next(n for n in zf.namelist() if n.lower().endswith(".asc")))
        arr = np.loadtxt(io.BytesIO(data), skiprows=5)
        assert arr.shape == (200, 200)
        area[(b - 6) * 200 : (b - 5) * 200, (a - 6) * 200 : (a - 5) * 200] = arr[::-1]
        print("OS", part, arr.min(), arr.max())
assert area.min() > -5
original = (
    np.load(Path(__file__).resolve().parents[2] / "Construction/Data/relief.npz")[
        "region"
    ].astype("f4")
    * 0.01
    - 42.0
)
area -= 42.0
xmin, xmax, ymin, ymax = -4700.0, 1300.0, -1300.0, 2700.0


def ex(x, y):
    return np.maximum(np.maximum(xmin - x, x - xmax), np.maximum(ymin - y, y - ymax))


def elevation(x, y):
    fx = np.clip(x, xmin, xmax)
    fy = np.clip(y, ymin, ymax)
    coarse = map_coordinates(
        area, [(y + 14200) / 50 - 0.5, (x + 14700) / 50 - 0.5], order=1, mode="nearest"
    )
    near = map_coordinates(
        original, [(fy + 1300) / 10, (fx + 4700) / 10], order=1, mode="nearest"
    )
    t = np.clip(ex(x, y) / 100.0, 0, 1)
    return (
        near
        + (coarse - near) * t * t * (3 - 2 * t)
        - np.maximum(0, x * x + y * y - 1800**2) / 14800000
    )


def visible(x, y, margin=0):
    d = np.hypot(x, y)
    az = np.degrees(np.arctan2(x, y)) % 360
    return (d <= 10600 - margin) & (az > 59) & (az < 273)


def rk(t):
    k = t.get("landuse") or t.get("natural") or t.get("leisure")
    if k in ("wood", "forest", "scrub", "orchard", "tree_row"):
        return 4
    if k in (
        "meadow",
        "grass",
        "greenfield",
        "plant_nursery",
        "park",
        "recreation_ground",
        "pitch",
        "golf_course",
        "allotments",
        "cemetery",
        "village_green",
        "heath",
    ):
        return 2
    if k in (
        "residential",
        "retail",
        "education",
        "school",
        "hospital",
        "construction",
        "university",
    ) or t.get("amenity") in ("school", "university"):
        return 5
    if (
        k in ("industrial", "commercial", "railway", "quarry", "brownfield")
        or t.get("amenity") == "parking"
    ):
        return 6
    if k in ("farmland", "farmyard"):
        return 1
    if k in ("water", "reservoir", "basin", "riverbank") or "water" in t:
        return 3
    return 0


# Raster masks drive the distant fields, tree belts and gardens. Roofs use
# individual mapped building footprints in the same metric coordinate system.
lo = -10800
top = 4500
step = 5
rshape = (3060, 4320)
xf = from_origin(lo, top, step, step)
grid = pyproj.Transformer.from_crs(4326, 27700, always_xy=True)
rows = []
xy = []
offsets = [0]


def val(f):
    try:
        return min(80, max(0, float(f.split(";")[0].lower().replace("m", "").strip())))
    except:
        return 0.0


class Shapes(osmium.SimpleHandler):
    def way(self, w):
        tags = w.tags
        isb = tags.get("building")
        kind = (
            9
            if isb
            else 7
            if tags.get("highway")
            in (
                "motorway",
                "primary",
                "secondary",
                "tertiary",
                "trunk",
                "residential",
                "unclassified",
            )
            else 8
            if tags.get("barrier") == "hedge" or tags.get("natural") == "tree_row"
            else rk(tags)
        )
        if not kind or len(w.nodes) < 2:
            return
        if kind not in (7, 8) and not w.is_closed():
            return
        node = w.nodes[0]
        if (
            not node.location.valid()
            or not -1.105 < node.lon < -0.745
            or not 51.34 < node.lat < 51.515
        ):
            return
        p = [(n.lon, n.lat) for n in w.nodes if n.location.valid()]
        if len(p) < (2 if kind in (7, 8) else 4):
            return
        xy.extend(p)
        offsets.append(len(xy))
        h = val(tags.get("height", "")) or val(tags.get("building:levels", "")) * 3.06
        rows.append((kind, isb, h, w.id))


extract = "https://download.geofabrik.de/europe/united-kingdom/england/berkshire-latest.osm.pbf"
Shapes().apply_file(str(fetch("berkshire.osm.pbf", extract)), locations=True)
print("OSM", len(rows), len(xy))
pts = np.asarray(xy)
del xy
x, y = grid.transform(pts[:, 0], pts[:, 1])
points = np.column_stack((x - 474700, y - 174200))
del pts, x, y
zones = []
roads = []
hedges = []
houses = []
records = []
for row, i, j in zip(rows, offsets, offsets[1:]):
    k, typ, h, ident = row
    xy = points[i:j]
    if k == 9:
        x, y = xy[0]
        if math.hypot(x, y) > 9800 or y > max(abs(x) * 0.51, 0) + 90:
            continue
        if math.hypot(x, y) < 750:
            continue
        p = shapely.Polygon(xy)
        if p.area < 14 or not p.is_valid:
            continue
        houses.append(p)
        records.append((typ, h, ident))
    elif k in (7, 8):
        p = shapely.LineString(xy)
        if p.length > 3:
            (roads if k == 7 else hedges).append(p)
    else:
        p = shapely.Polygon(xy)
        if p.area > 125:
            zones.append((p, k))
print("SHAPES", len(houses), len(zones), len(roads), len(hedges))
mask = lambda geoms: rf.rasterize(
    geoms, out_shape=rshape, transform=xf, all_touched=True, dtype="uint8", default_value=1
)
order = {1: 0, 5: 1, 6: 2, 2: 3, 4: 4, 3: 5}
zones.sort(key=lambda item: order[item[1]])
land = mask(zones)
hedge = mask(hedges)
street = mask(roads)
land[street > 0] = 7
occupied = mask(houses)


def sample(a, x, y):
    return a[
        np.clip(((top - y) / step).astype(int), 0, rshape[0] - 1),
        np.clip(((x - lo) / step).astype(int), 0, rshape[1] - 1),
    ]


# Terrain vertices touch the measured perimeter with a small overlapping
# skirt. Beyond that line they follow OS Terrain 50 at its actual height.
x, y = np.meshgrid(
    np.arange(-10650, 10651, 25, dtype="f4"), np.arange(-10650, 4301, 25, dtype="f4")
)
nr, nc = x.shape
u, v = x[:-1, :-1] + 12.5, y[:-1, :-1] + 12.5
ok = (ex(u, v) > 0) & visible(u, v)
r, c = np.where(ok)
ii = r * nc + c
face = np.vstack(
    [np.column_stack([ii, ii + 1, ii + 1 + nc]), np.column_stack([ii, ii + 1 + nc, ii + nc])]
)
z = elevation(x, y)
ed = ex(x, y) == 0
x[ed] = x[ed] + np.where(x[ed] == xmin, 3.2, np.where(x[ed] == xmax, -3.2, 0))
y[ed] = y[ed] + np.where(y[ed] == ymin, 3.2, np.where(y[ed] == ymax, -3.2, 0))
z[ed] -= 0.48
vert = np.column_stack([x.ravel(), y.ravel(), z.ravel()])
tx, ty = u[ok], v[ok]
mat = sample(land, tx, ty)
mat[mat == 7] = 5
mat = np.repeat(mat[None, :], 2, axis=0).ravel()


def save(name, v, f, keys, m):
    v = np.asarray(v, dtype="f4")
    f = np.asarray(f, dtype="i4")
    m = np.asarray(m, dtype="u1")
    assert (
        f.shape == (len(m), 3)
        and f.min() >= 0
        and f.max() < len(v)
        and m.max() < len(keys)
        and np.isfinite(v).all()
    )
    np.savez_compressed(target / (name + ".npz"), v=v, f=f, keys=np.array(keys), m=m)
    print("MESH", name, len(v), len(f), [int(v) for v in np.bincount(m)][:12], flush=True)


save(
    "Landforms",
    vert,
    face,
    ["82955d", "a79e64", "829a4e", "445d60", "445732", "7a8649", "8b867c"],
    mat,
)
# Oriented roof ridges and wall blocks at surveyed footprint positions.
hulls = shapely.minimum_rotated_rectangle(np.array(houses, dtype=object))
corners = shapely.get_coordinates(hulls).reshape(-1, 5, 2)[:, :4]
x, y = corners.mean(1).T
around = ex(x, y)
a = shapely.area(houses)
sel = (around > 0) & visible(x, y) & (a > np.maximum(20, (x * x + y * y) * 1.1e-6))
corners = corners[sel]
a = a[sel]
x = x[sel]
y = y[sel]
n = len(x)
props = [records[k] for k in np.flatnonzero(sel)]
e = np.asarray([h for t, h, k in props])
typs = np.asarray([t for t, h, k in props])
z = elevation(x, y)
u = corners[:, 1] - corners[:, 0]
v = corners[:, 2] - corners[:, 1]
swap = np.linalg.norm(u, axis=1) < np.linalg.norm(v, axis=1)
corners[swap] = np.roll(corners[swap], 1, axis=1)
# Keep detached buildings separated where a rectangle exceeds its footprint.
scale = np.clip(np.sqrt(a / shapely.area(hulls)[sel]), 0.72, 1)
centre = corners.mean(1)
corners = centre[:, None, :] + (corners - centre[:, None, :]) * scale[:, None, None]
mem = np.isin(
    typs,
    [
        "industrial",
        "commercial",
        "retail",
        "warehouse",
        "office",
        "apartments",
        "school",
        "hospital",
        "hotel",
        "university",
        "civic",
    ],
) | (a > 540)
shed = np.isin(typs, ["garage", "garages", "shed", "hut", "carport"]) | (a < 34)
h = np.where(shed, 2.65, np.where(mem, np.where(a > 1000, 11, 8.6), 5.8))
h = np.where(e > 0, e, h + rng.uniform(-0.55, 0.55, n))
roof = np.where(mem, 0.12, np.where(shed, 0.52, rng.uniform(1.75, 3, n)))
topv = np.empty((n, 10, 3))
topv[:, :4, :2] = corners
topv[:, 4:8, :2] = corners
topv[:, :4, 2] = (z - 2.6)[:, None]
topv[:, 4:8, 2] = (z + h)[:, None]
topv[:, 8, :2] = 0.5 * (corners[:, 0] + corners[:, 3])
topv[:, 9, :2] = 0.5 * (corners[:, 1] + corners[:, 2])
topv[:, 8:, 2] = (z + h + roof)[:, None]
base = np.array(
    [
        [0, 4, 5],
        [0, 5, 1],
        [1, 5, 6],
        [1, 6, 2],
        [2, 6, 7],
        [2, 7, 3],
        [3, 7, 4],
        [3, 4, 0],
        [5, 9, 6],
        [7, 8, 4],
        [4, 8, 9],
        [4, 9, 5],
        [7, 6, 9],
        [7, 9, 8],
    ]
)
polys = base[None, :, :] + (np.arange(n) * 10)[:, None, None]
wall = rng.integers(0, 6, n)
rid = np.where(mem, rng.integers(12, 15, n), rng.integers(6, 12, n))
mat = np.where(np.arange(14)[None, :] < 10, wall[:, None], rid[:, None])
save(
    "Neighbourhoods",
    topv.reshape(-1, 3),
    polys.reshape(-1, 3),
    [
        "b38770",
        "c3b599",
        "d6c5aa",
        "aa826b",
        "ab7559",
        "aa9680",
        "655857",
        "8f5447",
        "90533d",
        "6f6665",
        "695b56",
        "826757",
        "aea99d",
        "969391",
        "69757b",
    ],
    mat.ravel(),
)
# OSM tree rows, woodland and hedges govern density. Garden trees are
# sampled only on open ground, avoiding buildings, streets and the river.
blocked = (occupied > 0) | (street > 0) | (land == 3)
occupied2 = maximum_filter(occupied, size=3)
pr = np.array([0.0038, 0.0018, 0.018, 0.0, 0.40, 0.046, 0.006, 0.0], dtype="f4")[land]
pr = np.maximum(pr, np.where(hedge > 0, 0.16, 0.0))
pr[blocked] = 0.0
pr[(occupied2 > 0) & (hedge == 0)] = 0.0
i, j = np.where(rng.random(pr.shape, dtype=np.float32) < pr)
x = lo + step * (j + rng.uniform(0.15, 0.85, len(i)))
y = top - step * (i + rng.uniform(0.15, 0.85, len(i)))
d = np.hypot(x, y)
outside = ex(x, y) > 0
q = (
    visible(x, y)
    & (d < 10150)
    & (outside | ((d > 830) & (land[i, j] == 5)))
    & (rng.random(len(i)) < np.where(outside, 1.0, 0.34) * np.clip(4300 / d, 0.40, 1.0))
)
x = x[q]
y = y[q]
d = d[q]
wood = land[i[q], j[q]] == 4
z = elevation(x, y)
n = len(x)
h = np.where(wood, rng.uniform(11.5, 19.8, n), rng.uniform(6.8, 15.3, n))
w = rng.uniform(0.27, 0.49, n) * h
w *= np.clip(d / 5400, 1, 1.33)
shapes = np.zeros((n, 7, 3))
rot = rng.random(n) * 6.283
shapes[:, 0, :] = np.column_stack([x, y, z + h])
shapes[:, 6, :] = np.column_stack([x, y, z + h * 0.08])
for j in range(5):
    theta = j * math.tau / 5 + rot
    shapes[:, j + 1, :] = np.column_stack(
        [x + w * np.cos(theta), y + w * np.sin(theta), z + h * rng.uniform(0.41, 0.76, n)]
    )
ft = np.array(
    [[0, 1 + j, 1 + (j + 1) % 5] for j in range(5)]
    + [[6, 1 + (j + 1) % 5, 1 + j] for j in range(5)]
)
tri = ft[None, :, :] + (np.arange(n) * 7)[:, None, None]
cms = rng.integers(0, 8, n)
save(
    "Woodland",
    shapes.reshape(-1, 3),
    tri.reshape(-1, 3),
    ["37512b", "526339", "425f31", "395333", "617633", "687d41", "54693b", "536935"],
    np.repeat(cms, 10),
)
(target / "sources.json").write_text(json.dumps(info, indent=2))
print("SOURCES", info)
