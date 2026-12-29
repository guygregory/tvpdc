"""Build a private A4 review and locally self-contained, offline web map."""

import argparse
import base64
import csv
import json
import os
import re
import shutil
import zipfile
from pathlib import Path

import pymupdf as pdf
from drawings import DATA, ROOT
from playwright.sync_api import sync_playwright

REVIEW = DATA.parent
TOOLS = Path(__file__).resolve().parent
PDF = REVIEW / "TVPDC-review.pdf"
OFFLINE = "TVPDC-map.html"
PACKAGE = "TVPDC-review.zip"
FONT = REVIEW / "fonts/manrope-latin.woff2"
LICENSE = (REVIEW / "fonts/OFL.txt").read_text(encoding="utf-8")
INDEX = (REVIEW / "index.html").read_text(encoding="utf-8")
NOTES = """Thames Valley Park Data Centre
Independent site study · 28 December 2026 · Private review

Open TVPDC-map.html in a current browser. Its map, font, evidence and PDF
are included. No installation or network is needed to explore the map.
Only publisher links need internet access. A separate copy of the PDF is
included for printing at A4 landscape.

The default is the 33 kV illustration. Compare the 132 kV option, planning
parameters and existing site at the same zoom. Choose Inspect features to
open the evidence for a map element. Use Map guide for controls. In Sources,
see the two façade treatments and the limitations of the drawings.

This is an independent interpretation of outline application 262274.
The drawings caution against scaling. Dashed lines and mapped symbols
are approximate. Do not use the overlay for survey or construction work.
Review the alignment and open issues before changing the 3D model.

The data folder includes the projected GIS layer, tables and context map.
See DATA.md for units, provenance, caveats, licences and the build method.
The private research archive, public comments and original drawings are
excluded. Do not publish this packet without a rights and accuracy review.
"""


def browser(p):
    path = os.getenv("CHROMIUM") or shutil.which("chromium") or shutil.which("chromium-browser")
    return p.chromium.launch(executable_path=path, args=["--disable-dev-shm-usage"])


def b64(path):
    return base64.b64encode(path.read_bytes()).decode("ascii")


def style(text):
    return text.replace("fonts/manrope-latin.woff2", "data:font/woff2;base64," + b64(FONT))


def inline_data(include_pdf):
    files = {
        "overlay": json.loads((DATA / "site.geojson").read_text(encoding="utf-8")),
        "context": b64(DATA / "context.json.gz"),
    }
    if include_pdf:
        files["pdf"] = b64(PDF)
    data = json.dumps(files, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return "window.REVIEW_FILES=" + data + ";"


def visuals():
    names = {
        "vertical": "Front Raised View -Vertical Fins.jpg",
        "horizontal": "Front Raised View -Horizontal Louvres.jpg",
        "entrance": "Entrance Node-Horizontal Louvres.jpg",
    }
    with (DATA / "visual-references.csv").open(encoding="utf-8-sig") as f:
        items = {row["subject"]: row["url"] for row in csv.DictReader(f)}
    return {key: items[name] for key, name in names.items()}


def print_review():
    html = style((TOOLS / "print.html").read_text(encoding="utf-8"))
    mark = re.search(r'<svg class="mark".*?</svg>', INDEX, re.DOTALL).group()
    errors = []
    with sync_playwright() as p:
        b = browser(p)
        page = b.new_page(viewport={"width": 1123, "height": 794}, offline=True)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.emulate_media(media="print")
        page.set_content(html)
        page.add_script_tag(content=inline_data(False))
        page.add_script_tag(path=REVIEW / "map.js")
        page.add_script_tag(path=TOOLS / "print.js")
        layout = page.evaluate("(args)=>compose(...args)", [mark, visuals()])
        for n, item in enumerate(layout, 1):
            if item["overflow"] or item["gap"] < 0:
                errors.append(f"Layout issue on page {n}: {item}")
        output = page.pdf(print_background=True, prefer_css_page_size=True, tagged=True)
        b.close()
    with pdf.open(stream=output, filetype="pdf") as doc:
        assert len(doc) == len(layout) == 8, len(doc)
        doc.set_toc([[1, item["title"], i] for i, item in enumerate(layout, 1)])
        doc.set_metadata({})  # Drop the printer's wall-clock timestamps.
        doc.set_metadata(
            {
                "title": "Thames Valley Park Data Centre · Site and evidence review",
                "author": "Independent site study",
                "subject": "Outline planning application 262274 · Private review",
                "keywords": "Reading, Wokingham, Thames Valley Park, 262274",
            }
        )
        # Strip browser print timestamps. Keep text, tagging, hyperlinks and outline.
        content = doc.tobytes(garbage=4, deflate=True, no_new_id=True)
    if errors:
        (ROOT / ".work").mkdir(exist_ok=True)
        (ROOT / ".work/print-proof.pdf").write_bytes(content)
        raise ValueError(errors)
    PDF.write_bytes(content)
    print(f"{PDF.name} · {len(layout)} pages · {len(content):,} bytes")


def offline_page(out):
    css = style((REVIEW / "style.css").read_text(encoding="utf-8"))
    page = INDEX.replace(
        '<link rel="stylesheet" href="style.css">',
        "<style>\n" + css + "</style>\n<!--\n" + LICENSE + "\n-->",
    )
    for name in ["map.js", "evidence.js", "app.js"]:
        script = (REVIEW / name).read_text(encoding="utf-8")
        if name == "map.js":
            script = inline_data(True) + "\n" + script
        page = page.replace(
            f'<script src="{name}"></script>', "<script>\n" + script + "\n</script>"
        )
    assert "<script src=" not in page and 'href="style.css"' not in page
    (out / OFFLINE).write_text(page, encoding="utf-8")
    print(f"{OFFLINE} · {(out / OFFLINE).stat().st_size:,} bytes")


def package(out):
    # An allow-list prevents private originals, residents' submissions, build
    # files or evidence-provider HTML from slipping into the review export.
    files = [
        "features.csv",
        "alignment.csv",
        "heights.csv",
        "viewpoints.csv",
        "visual-references.csv",
        "site.geojson",
        "context.json.gz",
    ]
    if out.resolve() != REVIEW.resolve():
        shutil.copyfile(PDF, out / PDF.name)
    with zipfile.ZipFile(out / PACKAGE, "w", compression=zipfile.ZIP_DEFLATED) as z:

        def put(name, payload):
            # Preserve the evidence date as the packet timestamp, making two
            # exports from the same snapshot byte-identical on the same toolchain.
            info = zipfile.ZipInfo(name, date_time=(2026, 12, 28, 0, 0, 0))
            z.writestr(info, payload, compress_type=zipfile.ZIP_DEFLATED)

        put("README.txt", NOTES)
        put(OFFLINE, (out / OFFLINE).read_bytes())
        put(PDF.name, PDF.read_bytes())
        put("DATA.md", (REVIEW / "DATA.md").read_bytes())
        put("fonts/OFL.txt", (REVIEW / "fonts/OFL.txt").read_bytes())
        for name in files:
            put("data/" + name, (DATA / name).read_bytes())
    print(f"{PACKAGE} · {(out / PACKAGE).stat().st_size:,} bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rebuild-data",
        action="store_true",
        help="Re-read private source plans and the existing context map.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / ".work/dist",
        help="Directory for the offline HTML, PDF and ZIP.",
    )
    parser.add_argument("--pdf-only", action="store_true")
    args = parser.parse_args()
    if args.rebuild_data:
        import context_map
        import overlay

        overlay.build()
        context_map.build()
    print_review()
    if not args.pdf_only:
        out = args.out.resolve()
        if (ROOT.parent / "docs") in (out, *out.parents):
            raise ValueError("Use a private output folder outside the published site.")
        out.mkdir(parents=True, exist_ok=True)
        offline_page(out)
        package(out)


if __name__ == "__main__":
    main()
