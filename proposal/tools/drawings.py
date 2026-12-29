"""Register archived PDF plans to the campus grid and read drawing features.

PDF points are for registration and approximate cartography only. Never infer
a stated dimension from a sheet scale. Input indices refer to specific PDFs,
so verify the catalogue digests before using any of them.
"""

import csv
import hashlib
import math
import re
from pathlib import Path

import numpy as np
import pymupdf as pdf
import shapely as sh

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "review" / "data"
CONSTRUCTION = ROOT.parent / "ThamesValleyPark" / "Construction"
ORIGIN = np.array([474700.0, 174200.0])
with (ROOT / "catalogue.csv").open(encoding="utf-8") as f:
    CATALOGUE = list(csv.DictReader(f))
PLANS = {
    re.search(r"-PL-(.{7})-", row["title"])[1]: row
    for row in CATALOGUE
    if row["category"] == "Planning Plans"
}


def verified(row):
    path = ROOT / row["file"]
    with path.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != row["sha256"]:
            raise ValueError(f"Changed source {row['title']}. Review before updating.")
    return path


def colour(obj, attr="color"):
    return "".join(f"{round(c * 255):02x}" for c in obj.get(attr) or ())


def surfaces(geometry, minimum=0):
    """Yield polygons, including those in nested geometry collections."""
    if geometry.is_empty:
        return
    if geometry.geom_type == "Polygon":
        if geometry.area > minimum:
            yield geometry
    elif hasattr(geometry, "geoms"):
        for part in geometry.geoms:
            yield from surfaces(part, minimum)


def clean(geometry, tolerance=0.14, minimum=0.1):
    valid = sh.make_valid(geometry)
    parts = []
    for poly in surfaces(valid, minimum):
        holes = [ring for ring in poly.interiors if sh.Polygon(ring).area > minimum]
        parts.append(sh.Polygon(poly.exterior, holes).simplify(tolerance))
    return sh.union_all(parts, grid_size=0.01)


# Rotated location sheet. X in the PDF goes down, Y goes left.
def screen(point):
    return complex(2384 - point[1], -point[0])


def xy(z):
    return z.real, z.imag


def area(lines):
    return sh.build_area(sh.multilinestrings(sh.linestrings(lines)))


class Sheet:
    # Common segments of the red line, distributed around the perimeter.
    # Midpoints count once. The second copy of the same CAD strokes is ignored.
    controls = (1, 13, 16, 28, 31, 38, 40, 73, 119, 154)

    def __init__(self, key, reference=None):
        self.key = key
        with pdf.open(verified(PLANS[key])) as doc:
            page = doc[0]
            assert page.rotation == 90 and tuple(page.rect) == (0, 0, 2384, 1684)
            self.items = page.get_cdrawings(extended=True)
            self.words = page.get_text("words")
        # Only use the left (general arrangement) view on the two-option sheets.
        self.width = 1100 if key in ("IP-0001", "IP-0002") else 2384
        # DM has red office strokes preceding the boundary.
        red = self.strokes("ff0000")[-354:]
        assert len(red) == 354
        centres = np.mean(red, axis=1)
        if key == "EX-0000":
            # Labelled BNG grid lines at 50 m intervals on EX-0000.
            # Check each interior line rather than assuming nominal print scale.
            east = [803.28, 916.68, 1030.08, 1143.48, 1256.88, 1370.28, 1483.68]
            north = [1078.08, 964.68, 851.28, 737.88, 624.48, 511.08, 397.68]
            grey = self.strokes("aaaaaa")
            for axis, ticks in ((grey.real, east), (-grey.imag, north)):
                straight = np.ptp(axis, axis=1) < 0.001
                for tick in ticks:
                    assert np.any(straight & (abs(axis[:, 0] - tick) < 0.005))
            self.scale = 50 / np.mean(np.diff(east))
            self.offset = -complex(east[3], -north[4]) * self.scale
            self.reference = centres * self.scale + self.offset
            self.check = {"gridSpacingM": 50, "gridLines": 14}
        else:
            # One rotation, uniform scale and translation, no rubber sheeting.
            fit = np.array(self.controls)
            design = np.column_stack((centres[fit], np.ones(len(fit))))
            self.scale, self.offset = np.linalg.lstsq(design, reference[fit], rcond=None)[0]
            test = np.setdiff1d(np.arange(160), fit)
            residuals = abs(centres[test] * self.scale + self.offset - reference[test])
            self.check = {
                "controls": len(fit),
                "withheld": len(test),
                "rmsM": round(float(np.sqrt(np.mean(residuals**2))), 3),
                "maxM": round(float(residuals.max()), 3),
            }
            if residuals.max() > 0.1:
                raise ValueError(f"{key} does not fit EX-0000: {self.check}")
        self.check.update(
            rotationDeg=round(math.degrees(np.angle(self.scale)), 4),
            metresPerPoint=round(float(abs(self.scale)), 8),
            localOffsetM=list(np.round(xy(self.offset), 4)),
        )
        network = red * self.scale + self.offset
        edges = sh.multilinestrings(
            sh.linestrings(np.stack((network.real, network.imag), axis=-1).round(4))
        )
        self.boundary = sh.build_area(sh.node(edges))
        assert 53000 < self.boundary.area < 55000

    def point(self, p):
        return xy(self.scale * screen(p) + self.offset)

    def strokes(self, ink, width=None):
        result = []
        for d in self.items:
            if d["type"] != "s" or colour(d) != ink:
                continue
            if width is not None and abs(d["width"] - width) > 0.02:
                continue
            if d["rect"][0] >= 1450 or 2384 - d["rect"][3] >= self.width:
                continue
            for kind, *points in d["items"]:
                if kind == "l":
                    result.append([screen(p) for p in points])
        return np.asarray(result, dtype=complex).reshape((-1, 2))

    def lines(self, ink, width=None):
        z = self.strokes(ink, width) * self.scale + self.offset
        parts = np.stack((z.real, z.imag), axis=-1).round(4)
        return sh.line_merge(sh.node(sh.multilinestrings(sh.linestrings(parts))))

    def fill(self, i, ink, tolerance=0.14, minimum=0.1):
        fill = self.items[i]
        assert colour(fill, "fill") == ink, (self.key, i, ink)
        if fill["level"] == 0:
            x, y, r, b = fill["rect"]
            raw = sh.Polygon([self.point(pt) for pt in [(x, y), (x, b), (r, b), (r, y)]])
        else:
            clip = self.items[i - 1]
            assert clip["type"] == "clip"
            points = [[self.point(p) for p in item[1:]] for item in clip["items"]]
            raw = area(np.round(points, 4))
        shape = clean(raw, tolerance, minimum)
        if shape.is_empty:
            raise ValueError(f"Empty fill {self.key} {i}")
        return shape

    def fills(self, ink):
        return [
            i
            for i, obj in enumerate(self.items)
            if obj["type"] == "f"
            and colour(obj, "fill") == ink
            and obj["rect"][0] < 1450
            and 2384 - obj["rect"][3] < self.width
        ]
