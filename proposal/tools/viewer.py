"""Build the static viewer's linked map and its camera lookup.

Only the review's own UI, plotted data and licensed font go into docs/. The
review packet, original sources, comments and working files remain private.
The map can be rebuilt without Blender, a browser, a network or the archive.
"""

import argparse
import gzip
import json
import re
import sys

from drawings import CONSTRUCTION, DATA, ORIGIN, ROOT
from shapely.geometry import shape

REVIEW = DATA.parent
OUTPUT = ROOT.parent / "docs" / "map"


def locations(overlay):
    # The short-range camera collision field doesn't extend to the Thames
    # Path or London Road. Reuse the model's regional terrain, in metres.
    sys.path.insert(0, str(CONSTRUCTION))
    from sitegrid import ground

    assert list(ORIGIN) == overlay["metadata"]["origin"][:2]
    result = {}
    for feature in overlay["features"]:
        p = feature["properties"]
        geometry = shape(feature["geometry"])
        if geometry.is_empty or feature["id"] in result:
            raise ValueError(feature["id"])
        west, south, east, north = geometry.bounds
        x = (west + east) / 2 - ORIGIN[0]
        y = (south + north) / 2 - ORIGIN[1]
        item = {"name": p["name"], "at": [round(x, 2), round(y, 2)]}
        if p["layer"] == "photos":
            assert p["source"] == "SUMMER" and p["lensHeightM"] == 1.6
            assert p["easting"] == west and p["northing"] == south
            # The sheets give compass directions. A rectilinear perspective
            # here is for orientation only, never a verified photographic fit.
            item.update(
                bearing={"South": 180, "South East": 135, "North": 0}[p["direction"]],
                eye=round(ground(x, y) + p["lensHeightM"], 3),
            )
        else:
            item["span"] = round(max(east - west, north - south), 2)
        result[feature["id"]] = item
    return result


def page():
    html = (REVIEW / "index.html").read_text(encoding="utf-8")
    html = html.replace(
        "<head>",
        "<head>\n<!-- Generated from proposal/review by proposal/tools/viewer.py -->"
        '\n<meta name="viewer-map" content="1">',
    )
    html = html.replace('href="data:,"', 'href="../mark.svg"')
    html = re.sub(
        r'<a class="download" id="download".*?</a>',
        '<a id="standalone" class="download" href="../">Open 3D</a>',
        html,
        flags=re.DOTALL,
    )
    html = html.replace(
        "Open the review PDF for annotated static maps and the submitted height schedule.",
        "Enable canvas to compare the proposal with the existing campus.",
    )
    html = re.sub(
        r"<noscript>.*?</noscript>", "<noscript>Enable JavaScript to use this map.</noscript>", html
    )
    css = (REVIEW / "style.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="style.css">', "<style>\n" + css + "</style>")
    for name in ["map.js", "evidence.js", "app.js"]:
        code = (REVIEW / name).read_text(encoding="utf-8")
        html = html.replace(f'<script src="{name}"></script>', "<script>\n" + code + "\n</script>")
    assert "TVPDC-review.pdf" not in html and "<script src=" not in html
    return html.encode("utf-8")


def assets():
    overlay = (DATA / "site.geojson").read_bytes()
    # A plain JSON response permits normal HTTP compression and keeps the
    # map accessible in browsers without the 3D engine's gzip decoder.
    return {
        "index.html": page(),
        "fonts/manrope-latin.woff2": (REVIEW / "fonts/manrope-latin.woff2").read_bytes(),
        "fonts/OFL.txt": (REVIEW / "fonts/OFL.txt").read_bytes(),
        "data/context.json": gzip.decompress((DATA / "context.json.gz").read_bytes()),
        "data/site.geojson": overlay,
        "locations.json": (
            json.dumps(locations(json.loads(overlay)), ensure_ascii=False, indent=2) + "\n"
        ).encode(),
    }


def build(check=False):
    outputs = assets()
    extra = {p.relative_to(OUTPUT).as_posix() for p in OUTPUT.rglob("*") if p.is_file()} - outputs.keys()
    if extra:
        raise ValueError(f"Unexpected linked map files: {sorted(extra)}")
    for name, data in outputs.items():
        path = OUTPUT / name
        if check:
            if not path.is_file() or path.read_bytes() != data:
                raise ValueError(f"Stale or missing {name}. Run proposal/tools/viewer.py")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    print(
        f"Linked map · {len(outputs)} files · {len(json.loads(outputs['locations.json']))} camera locations"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    build(parser.parse_args().check)
