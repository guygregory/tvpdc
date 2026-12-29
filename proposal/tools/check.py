"""Offline regression checks for the review data, PDF and browser UI."""

import argparse
import csv
import gzip
import json
import re
import threading
import zipfile
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pymupdf as pdf
import shapely as sh
from build import OFFLINE, PACKAGE, PDF, REVIEW, browser
from drawings import CATALOGUE, DATA, ROOT
from playwright.sync_api import expect, sync_playwright
from shapely.geometry import shape

RAW = json.loads((DATA / "site.geojson").read_text(encoding="utf-8"))
INFO = RAW["metadata"]
FEATURES = {f["id"]: f for f in RAW["features"]}
SOURCES = {r["url"]: r for r in CATALOGUE}
CREDITS = {
    "https://www.openstreetmap.org/copyright",
    "https://opendatacommons.org/licenses/odbl/1-0/",
    "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
}


def table(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def document_url(url):
    base, _, dest = url.partition("#")
    assert base in SOURCES or base in CREDITS or base == INFO["url"], url
    if dest:
        assert dest.startswith("page=") and 1 <= int(dest[5:]) <= int(SOURCES[base]["pages"]), url


def check_geometry():
    assert RAW["crs"]["properties"]["name"].endswith("::27700")
    assert INFO["origin"] == [474700, 174200, 42]
    assert len(FEATURES) == len(RAW["features"]) == 85
    assert set(FEATURES) == {r["id"] for r in table("features")}
    for key, src in INFO["sources"].items():
        if key == "MODEL":
            baseline = json.loads((ROOT / "alignment/baseline.json").read_bytes())
            digest = baseline["sha256"]
            assert baseline["revision"] == src["revision"] and baseline["source"] == src["path"]
            assert len(baseline["buildings"]) == 5
            for n, ring in enumerate(baseline["buildings"], 1):
                local = sh.Polygon(ring)
                feature = FEATURES[f"campus-b{n}"]
                projected = sh.transform(local, lambda p: p + INFO["origin"][:2])
                assert projected.hausdorff_distance(shape(feature["geometry"])) < 0.01
        else:
            digest = SOURCES[src["url"]]["sha256"]
        assert src["sha256"] == digest, key
    for key, item in FEATURES.items():
        p = item["properties"]
        src = INFO["sources"][p["source"]]
        if p["source"] != "MODEL":
            assert p["page"] and int(SOURCES[src["url"]]["pages"]) >= p["page"]
        geom = shape(item["geometry"])
        assert geom.is_valid and not geom.is_empty and not geom.has_z, key
        assert (
            sh.box(474500, 173750, 474900, 174300).covers(geom)
            or p["layer"] == "photos"
            or key == "campus-b5"
        ), key
    g = {k: shape(r["geometry"]) for k, r in FEATURES.items()}
    site = g["application-boundary"]
    assert 54000 < site.area < 54050
    assert len(INFO["alignment"]) == 7
    for key, r in INFO["alignment"].items():
        if key == "EX-0000":
            assert r["gridLines"] == 14
        else:
            assert (r["controls"], r["withheld"]) == (10, 150)
            assert 0 < r["rmsM"] < r["maxM"] < 0.05
    for i, row in enumerate(INFO["modelComparison"], 1):
        current, dem = g[f"campus-b{i}"], g[f"demolition-b{i}"]
        assert site.covers(dem)
        assert abs(current.centroid.distance(dem.centroid) - row["offsetM"]) < 0.01
        assert abs((current & dem).area / (current | dem).area - row["overlap"]) < 0.001
    assert g["campus-b4"].disjoint(site) and g["campus-b5"].disjoint(site)
    for k in ["kv33", "kv132", "parameters"]:
        assert len(g[k + "-parking"].geoms) == 72
        assert all(l.is_ring for l in g[k + "-parking"].geoms)
        assert site.covers(g[k + "-sub"]) and site.covers(g[k + "-halls"])
    assert g["kv132-sub"].area > 2 * g["kv33-sub"].area
    assert g["kv132-service"].area > g["kv33-service"].area
    assert len(g["kv33-trees"].geoms) == 96 and len(g["kv132-trees"].geoms) == 91
    assert {k for k in g if k.startswith("impact-")} == {
        "impact-t" + str(i) for i in [33, 34, 36, 37]
    }
    assert not any(
        "relativeM" in f["properties"] for k, f in FEATURES.items() if k.startswith("kv")
    )
    levels = [f["properties"] for f in FEATURES.values() if "relativeM" in f["properties"]]
    assert len(levels) == len(table("heights")) == 10
    for p in levels:
        if p["key"] in ("lodge", "pressure"):
            assert p["groundAOD"] is p["topAOD"] is p["topLocal"] is None
        else:
            assert p["topAOD"] == p["relativeM"] + p["groundAOD"] == p["topLocal"] + 42
    assert FEATURES["parameters-halls"]["properties"]["topAOD"] == 73
    assert FEATURES["parameters-sub"]["properties"]["topAOD"] == 52.5
    photos = table("viewpoints")
    assert len(photos) == 14
    assert {r["viewpoint"] for r in photos if r["within_context"] == "False"} == {"8", "9"}
    for row in photos:
        document_url(row["url"])
        if row["season"] == "Summer":
            key = "photos-vp" + row["viewpoint"]
            assert g[key].coords[0] == (int(row["easting_m"]), int(row["northing_m"]))
            assert int(row["horizontal_fov_deg"]) == 90 and float(row["lens_height_agl_m"]) == 1.6
    views = table("visual-references")
    assert len(views) == 8 and len({row["sha256"] for row in views}) == 6
    for row in views:
        assert SOURCES[row["url"]]["sha256"] == row["sha256"]
        document_url(row["planning_url"] + "#page=" + row["related_pdf_page"])
    with gzip.open(DATA / "context.json.gz", "rt") as f:
        base = json.load(f)
    assert base["extent"] == [-4700, -1300, 1300, 2700]
    assert len(base["polygons"]["house"]) > 18000
    assert len(base["crowns"]) % 3 == 0
    print("Geometry, level calculations, registration, viewpoints and catalogue links passed.")


def check_export(out):
    with pdf.open(PDF) as doc:
        assert len(doc) == len(doc.get_toc()) == 8
        links = set()
        for n, page in enumerate(doc, 1):
            assert abs(page.rect.width - 842) < 2 and abs(page.rect.height - 595) < 2
            body = page.get_text()
            assert "Private review" in body and "Microsoft" not in body and len(body) > 900
            assert not re.search(r"\b(?:undefined|null|NaN)\b", body)
            assert all(page.rect.contains(pdf.Rect(block[:4])) for block in page.get_text("blocks"))
            for link in page.get_links():
                document_url(link["uri"])
                links.add(link["uri"])
        assert len(links) > 40
        assert INFO["sources"]["TR"]["url"] + "#page=2" in links
        print(
            f"PDF passed · 8 A4 pages · {len(links)} distinct links checked against source records."
        )
    if out:
        with zipfile.ZipFile(out / PACKAGE) as z:
            assert z.testzip() is None
            assert len(z.namelist()) == 12, z.namelist()
            assert not any(
                re.search(r"archive/|comments|\.xlsx|catalogue|(^|/)\.\.", k) for k in z.namelist()
            )
            assert z.read(OFFLINE) == (out / OFFLINE).read_bytes()
            assert z.read(PDF.name) == (out / PDF.name).read_bytes() == PDF.read_bytes()
            for path in DATA.iterdir():
                assert z.read("data/" + path.name) == path.read_bytes()
            assert z.read("DATA.md") == (REVIEW / "DATA.md").read_bytes()
        print("Portable ZIP matches the intended review files and contains no archived originals.")


@contextmanager
def server():
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(REVIEW))) as http:
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{http.server_port}/"
        finally:
            http.shutdown()
            thread.join()


def painted(page):
    page.evaluate(
        "() => new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())))"
    )


def fingerprint(page):
    painted(page)
    return page.locator("#plan").evaluate("""canvas=>{
      const {width:w,height:h}=canvas;
      const pixels=canvas.getContext('2d').getImageData(0,0,w,h).data;
      let n=0;
      for (let i=0; i<pixels.length; i+=4*107) n=(Math.imul(n,31)+pixels[i]+pixels[i+2])|0;
      return n;
    }""")


def check_links(page):
    page.click("nav [data-dialog=sources]")
    expect(page.locator("#sources")).to_be_visible()
    links = page.locator("#citations a").evaluate_all("a=>a.map(i=>i.href)")
    for url in links:
        document_url(url)
    assert any("page=14" in v for v in links) and any("page=16" in v for v in links)
    page.keyboard.press("Escape")
    expect(page.locator("#sources")).not_to_be_visible()


def choose(page, name):
    page.click("#inspect")
    page.locator("#featureButtons button").filter(has_text=name).first.click()
    expect(page.locator("#detail")).to_be_visible()
    for url in page.locator("#detail a").evaluate_all("a=>a.map(i=>i.href)"):
        document_url(url)


def check_controls(page, mobile=False):
    expect(page.locator('[data-voltage="33"]')).to_have_attribute("aria-pressed", "true")
    expect(page.locator("[data-view=illustration]")).to_have_attribute("aria-pressed", "true")
    assert not page.evaluate(
        "document.body.scrollWidth>innerWidth || document.body.scrollHeight>innerHeight"
    )
    if mobile:
        page.tap("#showLayers")
        expect(page.locator("#layersPanel")).to_be_visible()
        page.tap("[data-layer=green]")
        page.tap("#showLayers")
        page.tap('[data-voltage="132"]')
        expect(page.locator('[data-voltage="132"]')).to_have_attribute("aria-pressed", "true")
        page.tap("[data-view=parameters]")
        expect(page.locator("#mobileNote")).to_contain_text("Heights")
        choose(page, "Data halls")
        expect(page.locator("#detailBody")).to_contain_text("73 m")
        page.tap("#closeDetail")
        page.tap("#fit")
        page.tap("[data-view=existing]")
        page.tap("#showLayers")
        expect(page.locator("[data-layer=demolition]")).to_have_attribute("aria-checked", "true")
        return
    initial = fingerprint(page)
    page.click('[data-voltage="132"]')
    larger = fingerprint(page)
    assert initial != larger
    page.click("[data-layer=impact]")
    expect(page.locator("#treeCount")).to_have_text("79 removed · 52 retained")
    assert fingerprint(page) != larger
    page.click('[data-voltage="33"]')
    expect(page.locator("#treeCount")).to_have_text("75 removed · 56 retained")
    choose(page, "T36")
    expect(page.locator("#detailBody")).to_contain_text("Himalayan birch")
    page.click("#closeDetail")
    page.click("#fit")
    page.click("#reset")
    assert initial == fingerprint(page)
    box = page.locator("#stage").bounding_box()
    cx = page.locator("#inspect").evaluate("e=>parseFloat(e.style.left)")
    cy = (box["height"] + 12 - 71) / 2
    page.mouse.click(cx, box["y"] + cy)
    expect(page.locator("#detailBody h2")).to_contain_text("Data halls")
    page.keyboard.press("Escape")
    page.click("[data-view=parameters]")
    assert not page.locator("#option").is_visible()
    assert fingerprint(page) not in [initial, larger]
    expect(page.locator("[data-layer=zones]")).to_have_attribute("aria-checked", "true")
    page.mouse.click(cx, box["y"] + cy)
    expect(page.locator("#detailBody")).to_contain_text("73 m")
    page.click("#closeDetail")
    choose(page, "Security lodge")
    expect(page.locator("#detailBody")).to_contain_text("needs confirmation")
    page.click("#closeDetail")
    page.click("#fit")
    for layer in ["zones", "roads", "boundary", "green", "constraints", "grade", "demolition"]:
        before = fingerprint(page)
        page.click("[data-layer=" + layer + "]")
        assert fingerprint(page) != before, layer
    page.click("#reset")
    page.click("[data-view=existing]")
    expect(page.locator("[data-layer=demolition]")).to_have_attribute("aria-checked", "true")
    choose(page, "Building 3 demolition")
    expect(page.locator("#detailBody")).to_contain_text("2.02 m")
    page.click("#closeDetail")
    page.click("#fit")
    page.click("[data-layer=photos]")
    choose(page, "VP11")
    expect(page.locator("#detailBody")).to_contain_text("VP10")
    page.click("#closeDetail")
    page.click("[data-view=illustration]")
    expect(page.locator("[data-layer=photos]")).to_have_attribute("aria-checked", "true")
    page.click("#fit")
    page.click("#reset")
    page.click("#gridToggle")
    assert fingerprint(page) != initial
    page.click("#gridToggle")
    plan = page.locator("#plan")
    plan.focus()
    plan.press("End")
    expect(page.locator("#out")).to_be_disabled()
    plan.press("Home")
    plan.press("+")
    assert fingerprint(page) != initial
    plan.press("ArrowDown")
    plan.press("Home")
    assert fingerprint(page) == initial
    page.mouse.move(cx, box["y"] + cy)
    page.mouse.down()
    page.mouse.move(cx + 72, box["y"] + cy - 90, steps=3)
    page.mouse.up()
    assert fingerprint(page) != initial
    assert not page.locator("#detail").is_visible()
    page.mouse.wheel(0, -140)
    assert fingerprint(page) != initial
    page.click("#fit")
    check_links(page)
    page.click("nav [data-dialog=help]")
    page.click("#help [data-dialog=sources]")
    expect(page.locator("#sources")).to_be_visible()
    page.click("#sources .dismiss")
    with page.expect_download(timeout=15000) as download:
        page.click("#download")
    assert download.value.path().read_bytes() == PDF.read_bytes()


def check_browser(url, out, engine):
    errors = []
    with sync_playwright() as p:
        kind = getattr(p, engine)
        b = (
            browser(p)
            if engine == "chromium"
            else kind.launch(executable_path=kind.executable_path)
        )
        offline = out is not None
        for mobile in (False, True):
            size = {"width": 390, "height": 844} if mobile else {"width": 1280, "height": 720}
            # In Chromium, test the exact HTML in a network-disabled document.
            # WebKit treats file navigations as network failures in offline mode.
            # The route below denies all external traffic in every engine.
            page = b.new_page(
                viewport=size, has_touch=mobile, offline=offline and engine != "webkit"
            )
            page.set_default_timeout(12000)
            page.on("pageerror", lambda e: errors.append(str(e)))

            def intercept(route):
                dest = route.request.url
                if dest.startswith(("http:", "https:")) and (offline or not dest.startswith(url)):
                    errors.append("Unexpected network request " + dest)
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", intercept)
            if offline and engine == "chromium":
                page.set_content((out / OFFLINE).read_text(encoding="utf-8"))
            else:
                page.goto((out / OFFLINE).as_uri() if offline else url)
            page.wait_for_selector("html[data-ready=true]")
            assert "Microsoft" not in page.locator("body").inner_text()
            if offline:
                assert page.locator("script[src], link[rel=stylesheet]").count() == 0
            check_controls(page, mobile)
            if mobile:
                for width, height in [(320, 550), (844, 390), (390, 844)]:
                    page.set_viewport_size({"width": width, "height": height})
                    painted(page)
                    assert page.evaluate("document.body.scrollWidth<=innerWidth")
                    expect(page.locator("#showLayers")).to_be_visible()
            page.close()
            assert not errors, errors
        b.close()
        print(
            engine,
            "·",
            "offline packet" if out else "local server",
            "· desktop and touch checks passed.",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, help="Also check the specified standalone HTML and ZIP folder."
    )
    parser.add_argument("--engine", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--data-only", action="store_true")
    args = parser.parse_args()
    out = args.out.resolve() if args.out else None
    check_geometry()
    check_export(out)
    if not args.data_only:
        with server() as url:
            check_browser(url, None, args.engine)
        if out:
            check_browser(None, out, args.engine)


if __name__ == "__main__":
    main()
