"""Produce a private, offline drawing comparison using the registered floor fills."""

import argparse
import hashlib
import html
import json
from pathlib import Path
from string import Template

import pymupdf as pdf
from build import LICENSE, browser, style
from drawings import DATA, ROOT, surfaces
from floor_review import RESULT
from playwright.sync_api import sync_playwright
from shapely.affinity import rotate
from shapely.geometry import Point, shape

FLOORS = ("Ground", "First", "Second")


def diagrams(audit):
    # A common display rotation keeps the lake frontage at the top. Fits and
    # comparisons in floors.json remain in the east/north coordinate system.
    angle = -audit["sheets"]["IP-0103"]["fit"]["rotationDeg"]

    def path(key, colour, edge="#80aaa5", dashed=False, width=0.35):
        g = rotate(shape(audit["layers"][key]), angle, origin=(0, 0)).simplify(0.035)
        commands = []
        for poly in surfaces(g):
            for ring in [poly.exterior, *poly.interiors]:
                commands.append("M" + " ".join(f"{x:.2f},{-y:.2f}" for x, y in ring.coords) + "Z")
        dash = 'stroke-dasharray="2 1.4"' if dashed else ""
        return (
            f'<path d="{"".join(commands)}" fill-rule="evenodd" fill="{colour}" '
            f'stroke="{edge}" stroke-width="{width}" stroke-linejoin="round" {dash}/>'
        )

    def label(y, value, x=-46, kind=""):
        return f'<text x="{x}" y="{y}" class="{kind}">{value}</text>'

    header = label(7, "TOWARDS THE LAKE", kind="small-label")
    roof = (
        '<svg id="roofPlan" class="drawing" role="img" aria-label="Illustrative chiller footprint '
        'overlapping the electrical height zone towards the rear" viewBox="-123 0 154 166">'
        + header
        + path("parameters-admin", "#bde0ce")
        + path("parameters-electrical", "#d7e6e6")
        + path("parameters-halls", "#27766e", "#20554b")
        + path("parameters-generators", "#d7e6e6")
        + path("PP-0103-flues", "#516883")
        + path("illustrative-over-electrical", "#f3bc76", "none")
        + path("IP-0103-chiller", "none", "#fff", width=1.4)
        + path("IP-0103-chiller", "none", "#014d46", dashed=True, width=0.85)
        + label(31.5, "Offices   +22.5 m", x=-34)
        + label(61, "Data halls and rooftop plant", kind="light")
        + label(68, "+30.5 m", kind="light")
        + label(93.1, "Illustrative extension")
        + label(105.5, "Electrical   +22.5 m")
        + label(124, "SERVICE YARD", kind="small-label")
        + label(143, "Backup generators   +17 m")
        + label(156, "Flues   +30.5 m", kind="light")
        + "</svg>"
    )
    plates = []
    for ix, title in enumerate(FLOORS):
        ip = f"IP-010{ix}"
        pp = f"PP-010{ix}"
        active = "data-active" if ix == 0 else ""
        numbers = []
        for hall, loc in audit["hallLabels"][ip].items():
            p = rotate(Point(loc), angle, origin=(0, 0))
            numbers.append((p.x, label(round(-p.y + 2.1, 2), hall, round(p.x, 2), "number")))
        plates.append(
            f'<svg class="drawing" {active} data-level="{ix}" role="img" '
            f'aria-label="{title} floor with four illustrative rooms and parameter outlines" '
            'viewBox="-123 0 154 121">'
            + header
            + path(pp + "-halls", "#e1edee")
            + path(pp + "-electrical", "#d0e2e4")
            + path(ip + "-rooms", "#27766e", "#20554b")
            + path(ip + "-admin", "#8dceb6", "none")
            + path(pp + "-admin", "none", "#014d46", dashed=True, width=0.75)
            + "".join(v for _, v in sorted(numbers))
            + label(29, "Office", x=-38)
            + label(101, "Electrical")
            + "</svg>"
        )
    return roof, "".join(plates)


def document():
    raw = (DATA / "site.geojson").read_bytes()
    metadata = json.loads(raw)["metadata"]
    audit = json.loads(RESULT.read_text())
    if audit["overlaySha256"] != hashlib.sha256(raw).hexdigest():
        raise ValueError("Regenerate the floor review after changing the overlay")
    sources = metadata["sources"] | audit["sheets"]

    def ref(key, name=None, page=1):
        url = html.escape(sources[key]["url"])
        return f'<a href="{url}#page={page}">{name or key}</a>'

    rows = []
    for ix, title in enumerate(FLOORS):
        ip, pp = f"IP-010{ix}", f"PP-010{ix}"
        ids = audit["hallLabels"][ip]
        ordered = ", ".join(sorted(ids, key=lambda h: ids[h][0]))
        rows.append(
            f'<tr data-row="{ix}"><td>{title}</td><td>{ordered}</td><td>{ref(ip)}</td><td>{ref(pp)}</td></tr>'
        )
    roof, plates = diagrams(audit)
    base = (RESULT.parent / "index.html").read_text().split("<style>")[1].split("</style>")[0]
    content = Template(Path(__file__).with_name("floors.html").read_text()).substitute(
        base=style(base.replace("../review/fonts/", "fonts/")),
        mark=(ROOT.parent / "docs" / "mark.svg").read_text(),
        percent=round(audit["roof"]["fractionOfIllustrativeOutsideHallHeightFill"] * 100),
        roof=roof,
        plates=plates,
        rows="".join(rows),
        height=ref("PP-0002"),
        pproof=ref("PP-0103"),
        iproof=ref("IP-0103"),
        front=ref("PP-0003"),
        design=ref("DAS2", "Design and Access Statement, part 2, pp. 11–16", 11),
        credit=(
            f'<span>Independent study &nbsp; · &nbsp; <a href="{metadata["url"]}">Wokingham 262274</a>'
            " &nbsp; · &nbsp; 29 December 2026</span>"
            "<span>Derived from Twelve Architects drawings &nbsp; · &nbsp; Approximate plan comparison</span>"
        ),
    )
    return content.replace("</style>", "</style>\n<!--" + LICENSE + "-->")


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    content = document()
    errors = []
    with sync_playwright() as p:
        app = browser(p)
        page = app.new_page(offline=True, viewport={"width": 1280, "height": 820})
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.set_content(content)
        page.evaluate("document.fonts.ready")
        for width in [1280, 390, 320]:
            page.set_viewport_size({"width": width, "height": 800})
            for ix in [1, 2, 0]:
                page.locator(f'[data-floor="{ix}"]').click()
                assert page.locator(f'[data-level="{ix}"]').is_visible()
                assert page.locator(".drawing:visible").count() == 2
                assert page.locator(".number:visible").all_text_contents() == [
                    str(n + ix) for n in (10, 7, 4, 1)
                ]
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.emulate_media(media="print")
        page.set_viewport_size({"width": 1123, "height": 794})
        metrics = page.evaluate("""[...document.querySelectorAll('section')].map(s=>({
            title:s.querySelector('h1').textContent,
            spare:s.querySelector('footer').getBoundingClientRect().top-s.querySelector('main').getBoundingClientRect().bottom,
            overflow:s.scrollHeight-s.clientHeight
        }))""")
        print(metrics)
        assert not errors and all(item["spare"] >= 10 and not item["overflow"] for item in metrics)
        blob = page.pdf(prefer_css_page_size=True, tagged=True, print_background=True)
        app.close()
    with pdf.open(stream=blob, filetype="pdf") as doc:
        assert len(doc) == 2 and sum(len(pg.get_links()) for pg in doc) >= 13
        assert all("Independent study" in pg.get_text() for pg in doc)
        doc.set_metadata(
            {
                "title": "Thames Valley Park Data Centre · Roof and floor plans",
                "author": "Independent site study",
                "producer": "",
                "creator": "",
                "creationDate": "",
                "modDate": "",
            }
        )
        doc.set_toc([[1, m["title"], ix + 1] for ix, m in enumerate(metrics)])
        (out / "TVPDC-floor-review.pdf").write_bytes(doc.tobytes(garbage=4, deflate=True, no_new_id=True))
    (out / "TVPDC-floor-review.html").write_text(content)
    print("Checked two-page roof and floor comparison and phone controls.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / ".work" / "dist")
    build(parser.parse_args().out)
