"""Regression checks for the saved alignment evidence and standalone packet."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pymupdf as pdf
from build import browser
from drawings import DATA, ROOT
from playwright.sync_api import expect, sync_playwright

SOURCE = ROOT / "alignment"


def check_data(out):
    audit = json.loads((SOURCE / "registration.json").read_bytes())
    geo = (DATA / "site.geojson").read_bytes()
    assert audit["overlaySha256"] == hashlib.sha256(geo).hexdigest()
    info = json.loads(geo)["metadata"]
    assert info["origin"] == audit["reference"] == [474700, 174200, 42]
    assert audit["baselineRevision"] == "0140731"
    assert audit["exBlock"]["withheld"] == 150 and audit["exBlock"]["maxM"] < 0.05
    assert all(abs(a - b) < 0.01 for a, b in zip(audit["sensitivityShiftM"], [0.38, 1.98]))
    for n, building in enumerate(audit["buildings"], 1):
        assert n == building["number"]
        if n <= 3:
            assert building["existingDeltaM"] < 0.02
            ref = info["modelComparison"][n - 1]
            assert abs(building["offsetM"] - ref["offsetM"]) < 0.01
            assert abs(building["overlap"] - ref["overlap"]) < 0.001
        if n in (1, 2):
            assert building["overlap"] > 0.94 and building["ifMovedOverlap"] < 0.90
        if n == 3:
            assert building["ifMovedM"] == 0 and building["ifMovedOverlap"] < 0.95
            for side, target in (("SW", 3.3), ("NW", -0.2)):
                assert abs(building["roof"]["edges"][side]["medianM"] - target) < 0.1
        x0, y0, x1, y1 = building["roof"]["bounds"]
        cells = np.asarray(building["roof"]["cells"])
        assert cells.shape == (y1 - y0, x1 - x0) and cells.max() <= 5 and cells.min() == 0
    topo = audit["topography"]
    assert np.allclose(np.median(np.array(topo["matches"])[:, 2:], axis=0), topo["medianVectorM"], atol=0.001)
    assert len(topo["matches"]) == 285 and all(a["roadDistanceM"] < 1 for a in audit["access"])
    assert len(audit["labelChecks"]) == 9
    assert max(abs(e["terrain"] - e["level"]) for e in audit["labelChecks"]) < 1.13
    with pdf.open(out / "TVPDC-alignment.pdf") as doc:
        assert len(doc) == len(doc.get_toc()) == 4
        for p in doc:
            assert p.get_images() and p.get_links()
            assert "Independent study" in p.get_text()
    print("Checked drawing comparisons, terrain, DSM, access, summary arithmetic and PDF.")


def check_browser(out, engine):
    errors = []
    with sync_playwright() as p:
        kind = getattr(p, engine)
        b = browser(p) if engine == "chromium" else kind.launch(executable_path=kind.executable_path)
        page = b.new_page(viewport={"width": 1280, "height": 830}, offline=engine != "webkit")
        page.set_default_timeout(14000)
        page.on("pageerror", lambda exc: errors.append(str(exc)))

        def intercept(route):
            if route.request.url.startswith(("http:", "https:")):
                errors.append("Unexpected network request")
                route.abort()
            else:
                route.continue_()

        page.route("**/*", intercept)
        path = out / "TVPDC-alignment.html"
        if engine == "chromium":
            page.set_content(path.read_text())
        else:
            page.goto(path.as_uri())
        page.wait_for_selector('body[data-ready="true"]')
        assert page.locator("script[src],link[rel=stylesheet]").count() == 0
        assert "Microsoft" not in page.locator("body").inner_text()

        def pixels(key):
            return hashlib.sha256(page.locator("#" + key).evaluate("c=>c.toDataURL()").encode()).digest()

        for width in (1280, 390, 320, 844):
            page.set_viewport_size({"width": width, "height": 720 if width != 844 else 390})
            page.evaluate("()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))")
            assert page.evaluate("document.body.scrollWidth<=innerWidth"), width
            initial = pixels("site")
            page.click("button[data-k='132']")
            assert pixels("site") != initial
            page.click("button[data-k='0']")
            expect(page.locator("#siteCaption")).to_contain_text("Existing campus")
            page.click("button[data-k='33']")
            page.uncheck("#dem")
            assert pixels("site") != initial
            page.check("#dem")
            assert pixels("site") == initial
            before = pixels("roof")
            for n in (1, 2, 4, 3):
                page.click(f"button[data-n='{n}']")
                assert f"Building {n}" in page.locator("#roof").get_attribute("aria-label")
                assert (pixels("roof") == before) == (n == 3)
            page.check("#hypothesis")
            expect(page.locator("#roofCaption")).to_contain_text("Test only")
            assert pixels("roof") != before
            page.uncheck("#hypothesis")
            page.uncheck("#surface")
            assert pixels("roof") != before
            page.check("#surface")
            assert pixels("roof") == before
        page.close()
        b.close()
    assert not errors, errors
    print(engine, "· four widths, drawing layers, diagnostic shift and offline data passed.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=ROOT / ".work/dist")
    cli.add_argument("--engine", choices=["chromium", "firefox", "webkit"], default="chromium")
    args = cli.parse_args()
    check_data(args.out.resolve())
    check_browser(args.out.resolve(), args.engine)
