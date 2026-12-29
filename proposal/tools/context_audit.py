"""Count existing placements against the registered 2D plans without changing the scene."""

import argparse
import csv
import io
import json

import numpy as np
import shapely as sh
from drawings import CONSTRUCTION, DATA, ORIGIN, ROOT
from scipy.spatial.transform import Rotation
from shapely.affinity import translate
from shapely.geometry import shape

EXPORT = CONSTRUCTION / ".work" / "export"
SUMMARY = ROOT / "alignment" / "context.csv"
STYLES = ("Saloon-", "Estate-", "Hatch-")
BLOCKS = ("halls", "admin", "electrical", "fuel", "generators", "pressure", "sub", "tanks")


def projected_cars(poses):
    """Plan view of the existing exterior limits, including mirrors and pitch."""
    outlines = []
    for key in poses.files:
        if not key.startswith(STYLES):
            continue
        with np.load(EXPORT / (key + ".npz")) as mesh:
            points = np.unique(mesh["p"].reshape(-1, 3), axis=0)
        for row in poses[key]:
            xyz = Rotation.from_euler("xyz", row[3:6]).apply(points * row[6:9]) + row[:3]
            outlines.append(sh.MultiPoint(xyz[:, :2]).convex_hull)
    return np.asarray(outlines)


def audit():
    raw = json.loads((DATA / "site.geojson").read_text())
    assert raw["metadata"]["origin"] == [*ORIGIN, 42]
    plans = {f["id"]: translate(shape(f["geometry"]), *-ORIGIN) for f in raw["features"]}
    site = plans["application-boundary"]
    assert all(site.covers(plans[f"campus-b{i}"]) for i in (1, 2, 3))
    assert all(site.disjoint(plans[f"campus-b{i}"]) for i in (4, 5))
    catalogue = json.loads((EXPORT / "catalogue.json").read_text())
    with np.load(EXPORT / "placements.npz") as poses:

        def points(*prefixes):
            xy = np.vstack([poses[k][:, :2] for k in poses.files if k.startswith(prefixes)])
            return sh.points(xy)

        members = {
            "Parked cars, centres": points(*STYLES),
            "Parked cars, projected outlines": projected_cars(poses),
            "Barrier pivots": sh.points([arm["pivot"][:2] for arm in catalogue["booms"]]),
            "Street and walk lights, instanced": points("street · "),
            "Benches": points("Park bench"),
            "Canopy placement points": points("canopy-"),
            "Hedge placement points": points("hedge-"),
            "Thicket placement points": points("thicket-"),
            "Reed placement points": points("reed-"),
            "Distant planting points": points("cluster-", "far-"),
        }
    assert len(members["Parked cars, centres"]) == len(members["Parked cars, projected outlines"]) == 241
    assert len(members["Barrier pivots"]) == 2
    regions = {
        "application": site,
        "main_platform": plans["grade-main"],
        "substation_platform": plans["grade-sub"],
    }
    for option in ("kv33", "kv132"):
        regions[option + "_footprints"] = sh.union_all([plans[f"{option}-{k}"] for k in BLOCKS])
        regions[option + "_roads"] = plans[option + "-drive"].union(plans[option + "-service"])
        bays = plans[option + "-parking"].geoms
        assert len(bays) == 72 and all(b.is_ring for b in bays)
        regions[option + "_parking"] = sh.union_all([sh.Polygon(ring) for ring in bays])
    result = io.StringIO()
    writer = csv.writer(result, lineterminator="\n")
    writer.writerow(["existing_model", "total", *regions])
    for region in regions.values():
        sh.prepare(region)
    for name, items in members.items():
        counts = [int(sh.intersects(region, items).sum()) for region in regions.values()]
        writer.writerow([name, len(items), *counts])
    return result.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = audit()
    if args.check:
        if report != SUMMARY.read_text():
            raise ValueError("The context or overlay has changed. Review the placement counts.")
    else:
        SUMMARY.write_text(report)
    print(report, end="")
