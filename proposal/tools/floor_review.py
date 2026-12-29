"""Register the eight R2-03 floor and roof plans and compare selected 2D fills.

Use these approximate outlines to review relationships between drawings.
Stated levels come from the parameter plans. No elevations are inferred here.
"""

import argparse
import hashlib
import json
import math

import numpy as np
import shapely as sh
from drawings import (
    DATA,
    ORIGIN,
    PLANS,
    ROOT,
    Sheet,
    clean,
    colour,
    pdf,
    screen,
    verified,
    xy,
)
from shapely.affinity import translate
from shapely.geometry import shape

RESULT = ROOT / "alignment" / "floors.json"
# On the rotated IP sheets the red line has different breaks at the western
# entrance. These are the common segments in the same direction, before the
# repeated boundary strokes. The single legend line at the end is excluded.
SHARED = np.array([0, 7, *range(10, 26), *range(30, 160)])
IP_MATCH = np.array([0, 6, *range(10, 26), *range(28, 158)])
CONTROL = np.isin(SHARED, [0, 13, 16, 30, 31, 38, 40, 73, 119, 154])


class Floor(Sheet):
    """IP floor plans have a different page orientation and boundary sequence."""

    def __init__(self, key, reference):
        self.key = key
        self.width = 2384
        with pdf.open(verified(PLANS[key])) as doc:
            page = doc[0]
            assert page.rotation == 90 and tuple(page.rect) == (0, 0, 2384, 1684)
            self.items = page.get_cdrawings(extended=True)
            self.words = page.get_text("words")
        segments = np.asarray(
            [
                [screen(a), screen(b)]
                for item in self.items
                if colour(item) == "ff0000"
                for kind, a, b in item["items"]
                if kind == "l"
            ]
        )
        assert segments.shape == (355, 2)
        centres = segments[IP_MATCH].mean(axis=1)
        target = reference[SHARED]
        design = np.column_stack([centres[CONTROL], np.ones(CONTROL.sum())])
        self.scale, self.offset = np.linalg.lstsq(design, target[CONTROL], rcond=None)[0]
        error = abs(centres * self.scale + self.offset - target)
        if error.max() > 0.1:
            raise ValueError(f"Check shared linework for {key}")
        test = error[~CONTROL]
        self.check = {
            "controls": int(CONTROL.sum()),
            "withheld": len(test),
            "rmsM": round(float(np.sqrt(np.mean(test**2))), 3),
            "maxM": round(float(test.max()), 3),
            "rotationDeg": round(math.degrees(np.angle(self.scale)), 4),
            "metresPerPoint": round(float(abs(self.scale)), 8),
            "localOffsetM": list(np.round(xy(self.offset), 4)),
        }


def read_fill(sheet, index, ink):
    """Deal with interior rectangular cutouts as well as single-segment paths."""
    obj = sheet.items[index]
    assert obj["type"] == "f" and colour(obj, "fill") == ink
    if not obj["level"]:
        assert len(obj["items"]) == 1 and obj["items"][0][0] == "re"
        return sheet.fill(index, ink, 0.02, 0.03)
    clip = sheet.items[index - 1]
    assert clip["type"] == "clip"
    paths = []
    for item in clip["items"]:
        if item[0] == "l":
            paths.append([sheet.point(p) for p in item[1:]])
        elif item[0] == "re":
            a, b, c, d = item[1]
            ring = [sheet.point(p) for p in [(a, b), (c, b), (c, d), (a, d)]]
            paths.extend(zip(ring, ring[1:] + ring[:1]))
        else:
            raise ValueError(f"Unknown clip primitive {item[0]} on {sheet.key}")
    linework = sh.multilinestrings(sh.linestrings(np.round(paths, 4)))
    return clean(sh.build_area(sh.node(linework)), 0.02, 0.03)


def labels(sheet, word, after=None):
    return [
        sh.Point(sheet.point(((x + r) / 2, (y + b) / 2)))
        for i, (x, y, r, b, text, block, line, _) in enumerate(sheet.words)
        if text == word and (after is None or (i and sheet.words[i - 1][4:7] == (after, block, line)))
    ]


def hall_ids(sheet, rooms, level):
    names = {}
    assert len(sh.get_parts(rooms)) == 4
    for number in range(1 + level, 13, 3):
        matches = [p for p in labels(sheet, str(number), after="Hall") if rooms.contains(p)]
        assert len(matches) == 1
        (part,) = [g for g in sh.get_parts(rooms) if g.contains(matches[0])]
        assert any(part.contains(p) for p in labels(sheet, "Hall"))
        names[number] = list(np.round(part.centroid.coords[0], 2))
    assert len({tuple(v) for v in names.values()}) == 4
    return names


def review():
    site = (DATA / "site.geojson").read_bytes()
    data = json.loads(site)
    assert data["metadata"]["origin"] == [*ORIGIN, 42]
    ref = Sheet("EX-0000")
    sheets = {}
    plots = {}
    halls = {}

    def register(d, selected):
        title = PLANS[d.key]["title"]
        assert "R2-03" in title
        sheets[d.key] = {
            "title": title,
            "url": PLANS[d.key]["url"],
            "sha256": PLANS[d.key]["sha256"],
            "fit": d.check,
        }
        for name, index, ink in selected:
            g = read_fill(d, index, ink)
            assert g.area > 100 and g.is_valid, (name, d.key)
            plots[d.key + "-" + name] = g

    for level, (circulation, office) in enumerate([(190, 296), (259, 370), (238, 350)]):
        ip = Floor(f"IP-010{level}", ref.reference)
        register(
            ip,
            [
                ("admin", office, "96f1d3"),
                ("circulation", circulation, "ffffb3"),
                ("rooms", circulation + 2, "ffd7ff"),
            ],
        )
        halls[ip.key] = hall_ids(ip, plots[ip.key + "-rooms"], level)
        pp = Sheet(f"PP-010{level}", ref.reference)
        register(
            pp,
            [
                ("admin", 17, "96f1d3"),
                ("halls", 7 if level == 0 else 8, "ffbc9b"),
                ("electrical", 13, "ffa8a8"),
            ],
        )
    ip = Floor("IP-0103", ref.reference)
    pp = Sheet("PP-0103", ref.reference)
    register(ip, [("chiller", 16, "a2e3f9")])
    register(pp, [("chiller", 7, "a2e3f9"), ("flues", 14, "8080ff")])
    for sheet in (ip, pp):
        (pin,) = labels(sheet, "Chiller")
        assert plots[sheet.key + "-chiller"].contains(pin)
    assert plots["PP-0103-flues"].contains(labels(pp, "Flues")[0])

    for item in data["features"]:
        if item["id"] in (
            "parameters-halls",
            "parameters-electrical",
            "parameters-admin",
            "parameters-flues",
            "parameters-generators",
            "kv33-halls",
            "kv33-electrical",
            "kv33-admin",
            "zones-front",
        ):
            plots[item["id"]] = translate(shape(item["geometry"]), *-ORIGIN)
    actual = plots["IP-0103-chiller"]
    parameter = plots["PP-0103-chiller"]
    tall = plots["parameters-halls"]
    lower = plots["parameters-electrical"]
    excess = actual.difference(tall)
    plots["illustrative-over-electrical"] = excess.intersection(lower)
    remainder = actual.difference(tall.union(lower))
    summary = {
        "fractionOfIllustrativeOutsideHallHeightFill": round(excess.area / actual.area, 4),
        "fractionOfIllustrativeOutsideParameterRoof": round(
            actual.difference(parameter).area / actual.area, 4
        ),
        "fractionOfParameterRoofOutsideHallHeightFill": round(
            parameter.difference(tall).area / parameter.area, 4
        ),
        "fractionOfExtensionOverElectrical": round(
            plots["illustrative-over-electrical"].area / excess.area, 4
        ),
        "fractionOfIllustrativeOutsideBothHeightFills": round(remainder.area / actual.area, 4),
    }
    assert 0.10 < summary["fractionOfIllustrativeOutsideHallHeightFill"] < 0.13
    assert summary["fractionOfParameterRoofOutsideHallHeightFill"] < 0.002
    assert summary["fractionOfExtensionOverElectrical"] > 0.99
    assert len(sheets) == 8 and all(g.is_valid and not g.is_empty for g in plots.values())
    return {
        "originBNG": ORIGIN.astype(int).tolist(),
        "overlaySha256": hashlib.sha256(site).hexdigest(),
        "gridSource": PLANS[ref.key]["sha256"],
        "sheets": sheets,
        "hallLabels": halls,
        "roof": summary,
        "layers": {key: json.loads(sh.to_geojson(g)) for key, g in plots.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    audit = review()
    text = json.dumps(audit, ensure_ascii=False, separators=(",", ":")) + "\n"
    if args.check:
        if RESULT.read_text() != text:
            raise ValueError("Review changed floor drawings, overlay or clipping before updating floors.json")
    else:
        RESULT.write_text(text)
    print("Eight plans registered, twelve hall labels located.", audit["roof"])
