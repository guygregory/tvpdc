"""Register the revised lighting strategy's Appendix B to the agreed IP-0002 grid.

Run with the proposal environment and the locally archived source. The PDF
is landscape with a 270 degree page rotation. Its unrotated drawing axes
increase towards grid north and east respectively. Use three independent
building extents to fit scale and translation, then withhold the hall for QA.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pymupdf
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "alignment" / "lighting.json"
DATA = ROOT / "review" / "data" / "site.geojson"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def symbols(page):
    colours = {"ff9f7f": "electrical", "7fffdf": "admin", "ddc16e": "sub", "ffbf7f": "halls"}
    boxes = {k: [] for k in [*colours.values(), "poles", "heads"]}
    for item in page.get_cdrawings():
        colour = "".join(f"{round(k * 255):02x}" for k in item.get("color") or ())
        if item.get("fill") and colour in colours:
            boxes[colours[colour]].append(item["rect"])
        elif colour == "ff7f00" and len(item["items"]) == 4:
            # Each orange pole symbol has two concentric circles.
            boxes["poles"].append(item["rect"])
        elif colour == "ff0000" and item.get("fill"):
            boxes["heads"].append(item["rect"])
    return {k: np.array(v) for k, v in boxes.items()}


def register(info, boxes):
    origin = np.array(info["metadata"]["origin"][:2])
    site = {f["id"]: shape(f["geometry"]) for f in info["features"]}

    def controls(key):
        grid = np.array(site["kv132-" + key].bounds).reshape(2, 2) - origin
        pieces = boxes[key]
        if key == "halls":
            pieces = pieces[:4]  # omit the same hatch in the sheet furniture
        pdf = np.array([pieces[:, :2].min(axis=0), pieces[:, 2:].max(axis=0)])
        return grid, pdf[:, ::-1]

    control = [controls(k) for k in ("electrical", "admin", "sub")]
    grid, pdf = (np.vstack(points) for points in zip(*control))
    a, b = (points - points.mean(axis=0) for points in (grid, pdf))
    scale = np.sum(a * b) / np.sum(a * a)
    offset = pdf.mean(axis=0) - scale * grid.mean(axis=0)
    check, hall = controls("halls")
    error = np.abs((hall - offset) / scale - check).max()
    assert error < 0.18 and 6.38 < scale < 6.41, (scale, error)

    def centres(key, batch):
        rects = boxes[key].reshape(60, batch, 4)
        points = (rects[:, :, :2].min(axis=1) + rects[:, :, 2:].max(axis=1)) / 2
        return (points[:, ::-1] - offset) / scale

    poles = centres("poles", 2)
    heads = centres("heads", 10)
    lanterns = []
    for p, (dx, dy) in zip(poles, heads - poles):
        if p[0] > 180 and p[1] > 40:  # the additional symbol in the legend
            continue
        assert 0.68 < math.hypot(dx, dy) < 0.77
        lanterns.append([round(float(v), 3) for v in (*p, math.atan2(dy, dx))])
    assert len(lanterns) == 59
    return dict(pointsPerMetre=round(float(scale), 6), hallCheckMetres=round(float(error), 3),
                offset=offset.round(3).tolist(), origin=origin.tolist(), height=4, kelvin=2700,
                fields=["local east (m)", "local north (m)", "heading from +X (rad)"],
                lanterns=lanterns)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify the saved registration without writing it.")
    options = parser.parse_args()
    with (ROOT / "catalogue.csv").open(encoding="utf-8-sig") as f:
        source, = [r for r in csv.DictReader(f) if r["id"].endswith("75B312")]
    path = ROOT / source["file"]
    assert digest(path.read_bytes()) == source["sha256"]
    geo = DATA.read_bytes()
    with pymupdf.open(path) as doc:
        assert len(doc) == 22 and doc[-1].rotation == 270
        registration = register(json.loads(geo), symbols(doc[-1]))
    result = dict(document=source["id"], source=source["url"], page=22, sha256=source["sha256"],
                  overlaySha256=digest(geo), **registration)
    data = json.dumps(result, indent=2) + "\n"
    if options.check:
        if data != OUTPUT.read_text(encoding="utf-8"):
            raise SystemExit("Saved lighting registration differs from the revised plan")
    else:
        OUTPUT.write_text(data, encoding="utf-8")
    print("Registered 59 lights. Maximum held-out hall extent error in metres", result["hallCheckMetres"])


if __name__ == "__main__":
    main()
