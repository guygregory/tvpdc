"""Generate a compact, local context map from the existing offline inputs.

The context database is separate from the proposal. Map data © OpenStreetMap
contributors (ODbL 1.0). Contains Environment Agency information © Environment
Agency and/or database right (OGL v3). See Construction/Data/README.md.
"""

import gzip
import importlib
import json
import sys
from collections import defaultdict

import numpy as np
import shapely as sh
from drawings import CONSTRUCTION, DATA, surfaces

sys.path.insert(0, str(CONSTRUCTION))
c = importlib.import_module("campus")

# Preserve the existing viewer's full 6 km × 4 km extent.
REGION = c.REGION
NEAR = c.NEAR
CENTRE = NEAR.buffer(150)
MATERIALS = {
    "Pond": "water",
    "Planting bed": "hedge",
    "Flag": "court",
    "Concrete": "walk",
    "Gravel": "walk",
    "Kerb": "kerb",
    "Road blocks": "street",
    "Shell red": "court",
    "Asphalt": "parking",
    "Tarmac": "street",
    "Bay pavers": "parking",
    "Block": "court",
    "Entrance verge": "grass",
    "Lawn": "lawn",
    "Orchard": "wood",
    "Grass": "grass",
}


def coords(g):
    # Decimetres in the same local coordinate system as the 3D model.
    return np.rint(sh.get_coordinates(g) * 10).astype(int).flatten().tolist()


class Context:
    def __init__(self):
        self.grounds = c.Grounds()  # In memory only. Never call its save/export methods.
        self.polygons = defaultdict(list)
        self.lines = defaultdict(list)
        self.blocked = []
        self.peaks = []

    def polygon(self, name, g, tolerance=0.65, min_area=1):
        if g.is_empty:
            return
        if not g.is_valid:
            g = sh.make_valid(g)
        if not REGION.covers(g):
            g = g.intersection(REGION)
        for part in surfaces(g.simplify(tolerance), min_area):
            poly = sh.orient_polygons(part)
            self.polygons[name].append(
                [coords(poly.exterior)] + [coords(ring) for ring in poly.interiors]
            )

    def line(self, name, g, width=1, tolerance=0.4):
        if g.is_empty:
            return
        if not REGION.covers(g):
            g = g.intersection(REGION)
        for part in c.lines(g.simplify(tolerance)):
            self.lines[name].append([round(width * 10), coords(part)])

    def region(self):
        for kind, i, t, points, holes in c.features():
            if kind in ("road", "rail", "row", "waterway"):
                line = sh.LineString(points)
                if not line.intersects(REGION):
                    continue
                if kind == "road":
                    hw = t.get("highway")
                    if not hw or "tunnel" in t:
                        continue
                    name = (
                        "foot"
                        if hw in c.PEDS
                        else "major"
                        if hw.split("_")[0] in ("primary", "trunk", "motorway", "secondary")
                        else "road"
                    )
                    w = c.roadwidth(i, t)
                    if name != "foot":
                        self.blocked.append(line.buffer(w * 0.43, quad_segs=1))
                    if i != 146466750:
                        line = line.difference(NEAR)
                    self.line(name, line, w)
                elif kind == "rail" and t.get("railway") == "rail":
                    self.line("rail", line, 1.45)
                elif kind == "waterway" and not t.get("tunnel"):
                    self.line("stream", line, 2)
                elif kind == "row" and t.get("barrier") == "hedge":
                    self.line("row", line, 1.45)
            elif kind in ("house", "water", "land", "deck"):
                if len(points) < 3:
                    continue
                g = sh.Polygon(points, holes)
                if not g.intersects(REGION):
                    continue
                if kind == "house":
                    if i in c.BLOCK_IDS:
                        continue
                    self.blocked.append(g.buffer(1.2, quad_segs=1))
                    self.polygon("house", g, 0.15 if CENTRE.intersects(g) else 0.58)
                elif kind == "water":
                    self.blocked.append(g)
                    if i != 146466751:
                        self.polygon("water", g)
                elif kind == "deck":
                    self.polygon("deck", g)
                elif kind == "land":
                    typ = (
                        t.get("natural") or t.get("landuse") or t.get("leisure") or t.get("amenity")
                    )
                    if typ in (
                        "grass",
                        "meadow",
                        "park",
                        "pitch",
                        "recreation_ground",
                        "golf_course",
                    ):
                        self.polygon("park", g)
                    elif typ in ("wood", "forest", "scrub"):
                        self.polygon("wood", g)
                    elif typ == "parking":
                        self.polygon("paving", g.buffer(0).difference(NEAR))

    def campus(self):
        for material, g in self.grounds.parts.items():
            self.polygon(MATERIALS[material], g, 0.11, 0.18)
        for bay in self.grounds.bays:
            self.line("bay", bay.polygon(-0.075).exterior, 0.14, 0.03)
        for i in c.LINKS:
            self.polygon("link", c.water(i), 0.1)
        for path, width, _ in self.grounds.hedges:
            self.line("row", path, width, 0.1)

    def vegetation(self):
        # Light cartographic texture from filtered LiDAR returns. No cinematic
        # infill, fabricated stems or individual retention decisions.
        near = self.grounds
        self.blocked.extend([near.built.buffer(2), near.pond, near.parking])
        self.blocked.extend(near.parts[k] for k in ("Tarmac", "Bay pavers", "Asphalt"))
        peaks = np.load(c.DATA / "crowns.npz")["peaks"].astype(float)
        x, y, height, spread = peaks.T
        take = (height > 35) & (height < 282) & (spread > -19) & sh.contains_xy(REGION, x, y)
        take[sh.STRtree(self.blocked).query(sh.points(x, y), predicate="intersects")[0]] = False
        for a, b, h, _ in peaks[take]:
            self.peaks.extend([int(a * 10), int(b * 10), round(min(52, max(15, h * 0.246)))])
        for a, b, h, _ in near.trees:
            self.peaks.extend([round(a * 10), round(b * 10), round(h * 2.3)])

    def write(self):
        content = {
            "extent": REGION.bounds,
            "polygons": self.polygons,
            "lines": self.lines,
            "crowns": self.peaks,
            "units": "decimetres except extent in metres",
            "attribution": "© OpenStreetMap contributors, ODbL 1.0. Contains Environment Agency "
            "information © Environment Agency and/or database right, OGL v3.0.",
        }
        raw = json.dumps(content, separators=(",", ":"), allow_nan=False).encode()
        DATA.mkdir(parents=True, exist_ok=True)
        path = DATA / "context.json.gz"
        path.write_bytes(gzip.compress(raw, compresslevel=7, mtime=0))
        print(
            f"{sum(map(len, self.polygons.values()))} polygons, "
            f"{sum(map(len, self.lines.values()))} lines, {len(self.peaks) // 3} canopy marks. "
            f"{path.stat().st_size:,} bytes compressed."
        )


def build():
    base = Context()
    base.region()
    base.campus()
    base.vegetation()
    base.write()


if __name__ == "__main__":
    build()
