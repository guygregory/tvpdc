"""Build the evidence overlay. All shape measurements are indicative.

Use metric local geometry for calculations. Export a projected GIS collection
with explicit CRS and a separate table of stated and derived vertical values.
No construction or web viewer assets are modified.
"""

import csv
import json

import numpy as np
import shapely as sh
from drawings import (
    CATALOGUE,
    DATA,
    ORIGIN,
    PLANS,
    ROOT,
    Sheet,
    clean,
    surfaces,
    verified,
    xy,
)
from shapely.geometry import mapping
from viewpoints import photos

Z0 = 42
SITE = "https://planning.wokingham.gov.uk/FastWebPL/detail.asp?AltRef=262274"
REPORTS = {
    "PS": ("105C", "Planning statement · redacted"),
    "TA": ("B05D", "Transport assessment · part 1"),
    "DAS2": ("B03C", "Design and access · part 2"),
    "DAS3": ("B03D", "Design and access · part 3"),
    "DAS4": ("B03E", "Design and access · part 4"),
    "TREES": ("B30F", "Revised arboricultural statement"),
    "LVA": ("B073", "Landscape and visual appraisal"),
    "LVA7": ("B056", "Representative viewpoint map"),
    "SPRING": ("B057", "Spring panoramas · part 1"),
    "SUMMER": ("B058", "Summer comparisons · part 2"),
    "TR": ("C432", "Transport response · 18 December"),
}
ELEMENTS = {
    # ID: drawing fill, colour, label, height above proposed ground, platform.
    "halls": (12, "a2e3f9", "Data halls and rooftop plant", 30.5, "main"),
    "admin": (18, "96f1d3", "Administration and offices", 22.5, "main"),
    "electrical": (20, "ffd6c3", "Electrical equipment", 22.5, "main"),
    "fuel": (16, "d8b7a0", "Fuel cells", 16.5, "main"),
    "generators": (14, "cec09f", "Backup generators", 17, "main"),
    "flues": (6, "8080ff", "Generator flues", 30.5, "main"),
    "tanks": ([7, 8], "e9c896", "Ancillary plant and tanks", 10, "main"),
    "sub": (23, "c0c0c0", "Substation", 7.5, "sub"),
    "lodge": (10, "c4ffff", "Security lodge", 3, None),
    "pressure": (21, "e9c896", "Pressure reducing station", 3, None),
}
LEVELS = {"main": 42.5, "sub": 45}


def parking(d):
    """Find the 72 closed stall outlines, separately in each sheet."""
    lines = d.strokes("000000", 0.24) * d.scale + d.offset
    stalls = []
    for i in range(len(lines) - 3):
        q = lines[i : i + 4]
        if abs(q[0, 0] - q[-1, 1]) > 0.01 or max(abs(q[1:, 0] - q[:-1, 1])) > 0.01:
            continue
        if np.max(abs(np.sort(abs(q[:, 0] - q[:, 1])) - [2.5, 2.5, 5.0, 5.0])) < 0.1:
            stalls.append(sh.Polygon([xy(p) for p in q[:, 0]]))
    assert len(stalls) == 72 and sh.union_all(stalls).area > 890
    # Adjacent bays share edges. Keep the lines, not a merged polygon.
    return sh.MultiLineString([p.exterior for p in stalls])


def original(row, label):
    verified(row)
    return {
        "label": label,
        "title": row["title"],
        "url": row["url"],
        "revision": row["revision"],
        "received": row["received"],
        "sha256": row["sha256"],
    }


def write_table(name, rows):
    with (DATA / name).open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class Register:
    def __init__(self):
        self.sources = {}
        self.alignment = {}
        self.features = []
        self.compare = []
        self.heights = []
        self.platforms = {}
        self.loc = self.plan("EX-0000")
        for key, (suffix, label) in REPORTS.items():
            (row,) = [r for r in CATALOGUE if r["file"].endswith(suffix + ".pdf")]
            self.sources[key] = original(row, label)
        for key in ("PP-0300", "IP-0000", "IP-0100", "EX-0001"):
            self.cite(key)

    def cite(self, key):
        row = PLANS[key]
        self.sources[key] = original(row, key + " · " + row["revision"])

    def plan(self, key):
        self.cite(key)
        d = Sheet(key, None if key == "EX-0000" else self.loc.reference)
        self.alignment[key] = d.check
        return d

    def add(self, layer, item, name, shape, source, page=1, **props):
        assert not shape.is_empty and shape.is_valid, (layer, item)
        # Rounding for transport is unrelated to real-world accuracy.
        projected = sh.transform(shape, lambda p: np.round(p + ORIGIN, 2))
        if not projected.is_valid:
            projected = sh.set_precision(sh.transform(shape, lambda p: p + ORIGIN), 0.01)
        assert projected.is_valid and not projected.is_empty, (layer, item)
        data = dict(
            layer=layer,
            key=item,
            name=name,
            source=source,
            page=page,
            geometryStatus="Approximate" if source != "MODEL" else "Existing model",
            **props,
        )
        self.features.append(
            {
                "type": "Feature",
                "id": f"{layer}-{item}",
                "properties": data,
                "geometry": mapping(projected),
            }
        )

    def existing(self):
        self.add(
            "application",
            "boundary",
            "Application boundary",
            self.loc.boundary.simplify(0.06),
            "EX-0000",
        )
        # Use the frozen 0140731 rings even if a viewer rebuild changes its
        # cameras, scenario list or descriptive metadata.
        baseline = json.loads((ROOT / "alignment/baseline.json").read_bytes())
        self.sources["MODEL"] = {
            "label": "Existing model",
            "title": "Campus building footprints",
            "revision": baseline["revision"],
            "path": baseline["source"],
            "sha256": baseline["sha256"],
        }
        offices = [sh.Polygon(ring) for ring in baseline["buildings"]]
        assert len(offices) == 5
        for index, office in enumerate(offices, 1):
            self.add("campus", f"b{index}", f"Building {index}", office, "MODEL", None)
        d = self.plan("DM-0000")
        for n, i in enumerate([7, 11, 15], 1):
            demolition = d.fill(i, "ffb9b9")
            office = offices[n - 1]
            delta = np.subtract(demolition.centroid.coords[0], office.centroid.coords[0])
            self.compare.append(
                {
                    "building": n,
                    "eastM": round(delta[0], 2),
                    "northM": round(delta[1], 2),
                    "offsetM": round(float(np.linalg.norm(delta)), 2),
                    "overlap": round((office & demolition).area / (office | demolition).area, 3),
                }
            )
            self.add("demolition", f"b{n}", f"Building {n} demolition", demolition, d.key)
        for n, i in enumerate([9, 13], 1):
            self.add(
                "demolition",
                f"link{n}",
                f"Link between Buildings {n} and {n + 1}",
                d.fill(i, "ffb9b9"),
                d.key,
            )

    def ground(self):
        d = self.plan("PP-0001")
        zones = sorted(sh.get_parts(sh.build_area(d.lines("00a600"))), key=lambda p: -p.area)
        assert len(zones) == 2
        for k, name, zone in zip(["main", "sub"], ["Main platform", "Substation platform"], zones):
            self.platforms[k] = zone
            self.add("grade", k, name, zone, d.key, groundAOD=LEVELS[k], groundLocal=LEVELS[k] - Z0)

        # Existing edge levels have labels but no crosshairs on the drawing.
        levels = {39.10, 39.40, 41.40, 42.68, 48.60, 51.65, 49.06, 45.60, 42.43}
        for x, y, right, bottom, label, *_ in d.words:
            if label not in {f"+{z:.2f}" for z in levels}:
                continue
            z = float(label)
            self.add(
                "edge",
                f"level{round(z * 100)}",
                "Existing edge level",
                sh.Point(d.point(((x + right) / 2, (y + bottom) / 2))),
                d.key,
                existingAOD=z,
                anchor="Label centre only",
            )
            levels.remove(z)
        assert not levels

    def limits(self):
        d = self.plan("PP-0003")
        self.add("zones", "main", "Data centre development area", d.fill(41, "ff9d9d"), d.key)
        self.add("zones", "sub", "Substation development area", d.fill(48, "c0c0c0"), d.key)
        self.add("zones", "band", "Frontage tolerance", d.fill(39, "ffce8e"), d.key)
        self.add("zones", "front", "Fixed frontage alignment", d.lines("ff8040", 1.92), d.key)
        for i, key, label in [(43, "main", "Main access"), (45, "second", "Secondary access")]:
            self.add("access", key, label, d.fill(i, "ff0000").centroid, d.key)
        # Keep the actual hatch strokes. Do not invent an underground asset path.
        self.add("constraints", "gas", "Gas main exclusion zone", d.lines("ff00ff", 0.24), d.key)
        self.add("constraints", "fence", "Security fence", d.lines("0000ff", 2.76), d.key)
        self.add("constraints", "walls", "Retaining walls", d.lines("00ffff", 2.76), d.key)

    def circulation(self, d, layer):
        road_ids = d.fills("808080")[-2:]
        roads = [d.fill(i, "808080") for i in road_ids]
        main, secondary = sorted(roads, key=lambda g: -g.area)
        self.add(layer, "drive", "Main drive and circulation", main, d.key)
        self.add(layer, "service", "Substation and emergency access", secondary, d.key)
        self.add(layer, "parking", "Parking bays", parking(d), d.key, spaces=72)
        # The IP landscape wash has holes for pictorial tree symbols.
        areas = [
            sh.Polygon(p.exterior)
            for i in d.fills("dce4d7")
            for p in surfaces(d.fill(i, "dce4d7"), 5)
        ]
        green = clean(sh.union_all(areas), tolerance=0.2)
        self.add(layer, "green", "Retained or enhanced landscape", green, d.key)

    def parameters(self):
        d = self.plan("PP-0002")
        self.circulation(d, "parameters")
        for key, (index, ink, name, height, platform) in ELEMENTS.items():
            ids = index if isinstance(index, list) else [index]
            geometry = sh.union_all([d.fill(i, ink) for i in ids])
            ground = LEVELS.get(platform)
            if ground is not None:
                assert geometry.difference(self.platforms[platform]).area < geometry.area * 0.002
            else:
                assert all(geometry.disjoint(p) for p in self.platforms.values())
            top = ground + height if ground is not None else None
            local = top - Z0 if top is not None else None
            self.add(
                "parameters",
                key,
                name,
                geometry,
                d.key,
                relativeM=height,
                groundAOD=ground,
                topAOD=top,
                topLocal=local,
                groundSource="PP-0001" if platform else None,
            )
            self.heights.append(
                {
                    "element": name,
                    "height_stated_m": height,
                    "height_plan": "PP-0002 R2-03 p1",
                    "ground_stated_m_AOD": ground,
                    "ground_plan": "PP-0001 R2-03 p1",
                    "top_derived_m_AOD": top,
                    "top_derived_local_m": local,
                    "basis": "Parameter labels" if platform else "Ground unresolved",
                    "height_url": self.sources[d.key]["url"],
                    "ground_url": self.sources["PP-0001"]["url"],
                }
            )

    def illustration(self, voltage):
        d = self.plan("IP-0001" if voltage == 33 else "IP-0002")
        layer = f"kv{voltage}"
        self.circulation(d, layer)
        for key, ink in [
            ("admin", "96f1d3"),
            ("halls", "ffbc9b"),
            ("electrical", "ffa8a8"),
            ("generators", "cec09f"),
            ("fuel", "d8b7a0"),
            ("pressure", "e9c896"),
            ("sub", "c49270"),
            ("tanks", "5d5d5d"),
        ]:
            ids = d.fills(ink)
            assert len(ids) == (5 if key == "tanks" else 1)
            geometry = sh.union_all([d.fill(i, ink) for i in ids])
            name = ELEMENTS[key][2]
            if key == "halls":
                name = "Data halls"
            if key == "sub":
                name = f"{voltage} kV substation"
            self.add(layer, key, name, geometry, d.key)
        # Grey symbols on the IP sheets denote existing trees. Clip the
        # symbols to the red line and keep them distinct from proposed trees.
        crowns = sh.union_all([d.fill(i, "cccccc", 0.17, 0.3) for i in d.fills("cccccc")])
        crowns = clean(crowns.intersection(self.loc.boundary), 0.15)
        self.add(layer, "crowns", "Existing tree canopies on the plan", crowns, d.key)
        trees = []
        assert len(d.fills("260000")) == len(d.fills("7ba552"))
        for i in d.fills("260000"):
            p = self.midpoint(d, i)
            trees.append(p)
        assert len(trees) == (96 if voltage == 33 else 91)
        self.add(layer, "trees", "Illustrative planting", sh.MultiPoint(trees), d.key)
        # Use each option's own walls and fencing when the layer is on.
        self.add(layer, "fence", "Security fence", d.lines("0000ff", 2.76), d.key)
        self.add(layer, "walls", "Retaining walls", d.lines("00ffff", 2.76), d.key)

    @staticmethod
    def midpoint(d, i):
        x0, y0, x1, y1 = d.items[i]["rect"]
        return d.point(((x0 + x1) / 2, (y0 + y1) / 2))

    def tree_changes(self):
        # Read off the labelled stem marks on p85, in unrotated PDF points.
        # The report's own grid is independent of the red-line registration.
        points = [
            (33, "Pin oak", 1762, 671),
            (34, "Pin oak", 1824, 492),
            (36, "Himalayan birch", 1788, 434),
            (37, "Holm oak", 1787, 448),
        ]
        for n, name, x, y in points:
            stem = sh.Point((x - 1022) / 5.6694, (336 - y) / 5.6694)
            self.add(
                "impact",
                f"t{n}",
                f"T{n} · {name}",
                stem,
                "TREES",
                85,
                status33="Retained",
                status132="Removed",
                tablePage=24,
            )

    def viewpoints(self):
        records = list(photos(self.sources))
        write_table("viewpoints.csv", records)
        for r in records:
            if r["source"] != "SUMMER":
                continue
            n = r["viewpoint"]
            self.add(
                "photos",
                f"vp{n}",
                f"VP{n} · {r['location']}",
                sh.Point(r["local_x_m"], r["local_y_m"]),
                "SUMMER",
                r["pdf_page"],
                viewpoint=n,
                easting=r["easting_m"],
                northing=r["northing_m"],
                direction=r["direction"],
                time=r["time"],
                horizontalFovDeg=r["horizontal_fov_deg"],
                lensHeightM=r["lens_height_agl_m"],
                viewType=r["visualisation_type"],
                note=r["note"],
                springPage=n if n <= 10 else None,
            )

    def appearance(self):
        # Visual references can inform interpretation only. Never feed image
        # coordinates, shadows or perspective into the metric registration.
        uses = {
            "Front Raised View -Vertical Fins.jpg": (
                "Vertical fins",
                14,
                "Front glazing, vertical blades and dark roof screen",
            ),
            "Treetop Diagonal View-Vertical Fins.jpg": (
                "Vertical fins",
                14,
                "Vertical screening across the office and hall elevations",
            ),
            "Front Raised View -Horizontal Louvres.jpg": (
                "Horizontal louvres",
                16,
                "Pale bands between glazed office levels and horizontal screening",
            ),
            "Treetop Diagonal View-Horizontal Louvres.jpg": (
                "Horizontal louvres",
                16,
                "Relationship of the upper screen to the administration frontage",
            ),
            "Entrance Node-Horizontal Louvres.jpg": (
                "Horizontal louvres",
                16,
                "Curved glazed corner and recessed service entrance in this concept",
            ),
            "Site Axo detailed.jpg": (
                "Context only",
                None,
                "Relationship to the lake, separate side compounds and roof equipment",
            ),
        }
        rows = []
        for r in CATALOGUE:
            if r["title"] not in uses or r["category"] != "Website image":
                continue
            verified(r)
            concept, page, observation = uses[r["title"]]
            rows.append(
                {
                    "role": "Secondary visual reference only",
                    "concept": concept,
                    "subject": r["title"],
                    "observation": observation,
                    "related_planning_pdf": "Design and access statement part 2"
                    if page
                    else "Illustrative site plan IP-0000",
                    "related_pdf_page": page or 1,
                    "url": r["url"],
                    "archive_file": r["file"],
                    "sha256": r["sha256"],
                    "appears_on": r["appears_on"],
                    "planning_url": self.sources["DAS2" if page else "IP-0000"]["url"],
                }
            )
        assert len(rows) == 8 and len({r["sha256"] for r in rows}) == 6
        write_table("visual-references.csv", rows)

    def feature_register(self):
        rows = []
        for feature in self.features:
            p = feature["properties"]
            key = p["source"]
            src = self.sources[key]
            role = {
                "DM": "Demolition plan",
                "IP": "Illustrative layout",
                "PP": "Submitted parameter",
                "EX": "Location plan",
            }.get(key[:2])
            if not role:
                role = {
                    "MODEL": "Model context",
                    "TREES": "Tree assessment",
                    "SUMMER": "Viewpoint study",
                }[key]
            datum = "No level"
            if "relativeM" in p:
                datum = "Height above proposed ground, m"
            if p["layer"] in ("grade", "edge"):
                datum = "Metres above Ordnance Datum"
            state = p["geometryStatus"]
            if p["layer"] == "photos":
                state = "Reported camera coordinates"
            if p["layer"] == "edge":
                state = "Label centre only"
            if p["key"] in ("trees", "crowns"):
                state = "Illustrative symbols"
            page = p["page"]
            rows.append(
                {
                    "id": feature["id"],
                    "feature": p["name"],
                    "role": role,
                    "source": key,
                    "revision": src["revision"],
                    "pdf_page": page,
                    "geometry": feature["geometry"]["type"],
                    "horizontal": "EPSG:27700, metres",
                    "location_basis": state,
                    "vertical": datum,
                    "source_title": src["title"],
                    "link": src["url"] + "#page=" + str(page) if page else src["path"],
                }
            )
        write_table("features.csv", rows)

    def write(self):
        DATA.mkdir(parents=True, exist_ok=True)
        metadata = {
            "date": "2026-12-28",
            "application": "262274",
            "url": SITE,
            "origin": [*ORIGIN, Z0],
            "axes": "Easting, northing (m). Height datum ODN.",
            "accuracy": "Approximate drawing registration. No survey or legal dimensions.",
            "siteHa": round(self.loc.boundary.area / 10000, 2),
            "alignment": self.alignment,
            "modelComparison": self.compare,
            "sources": self.sources,
        }
        collection = {
            "type": "FeatureCollection",
            "name": "TVPDC · indicative review",
            "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::27700"}},
            "metadata": metadata,
            "features": self.features,
        }
        path = DATA / "site.geojson"
        path.write_text(
            json.dumps(collection, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            + "\n",
            encoding="utf-8",
        )
        self.feature_register()
        write_table("heights.csv", self.heights)
        write_table("alignment.csv", self.compare)
        print(
            f"{len(self.features)} features, {metadata['siteHa']} ha, {path.stat().st_size:,} bytes"
        )
        print(self.compare)


def build():
    DATA.mkdir(parents=True, exist_ok=True)
    register = Register()
    register.existing()
    register.ground()
    register.limits()
    register.parameters()
    for voltage in [33, 132]:
        register.illustration(voltage)
    register.tree_changes()
    register.viewpoints()
    register.appearance()
    register.write()


if __name__ == "__main__":
    build()
