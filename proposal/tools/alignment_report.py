"""Package the geographical review as a standalone HTML file and a four-page PDF."""

import argparse
import hashlib
import json
from pathlib import Path

import pymupdf as pdf
from build import LICENSE, REVIEW, browser, inline_data, style
from drawings import DATA, ROOT
from playwright.sync_api import sync_playwright

FOLDER = ROOT / "alignment"


def export(out):
    out.mkdir(exist_ok=True, parents=True)
    audit = (FOLDER / "registration.json").read_text(encoding="utf8")
    if json.loads(audit)["overlaySha256"] != hashlib.sha256((DATA / "site.geojson").read_bytes()).hexdigest():
        raise ValueError("The overlay has changed. Re-run tools/registration.py before packaging.")
    html = (FOLDER / "index.html").read_text().replace("../review/fonts/", "fonts/")
    html = style(html).replace("</style>", "</style>\n<!--" + LICENSE + "-->")
    js = "\n".join(
        [
            inline_data(False),
            "window.AUDIT=" + audit + ";",
            (REVIEW / "map.js").read_text(),
            (FOLDER / "report.js").read_text(),
        ]
    )
    html = html.replace(
        '<script src="../review/map.js"></script>\n<script src="report.js"></script>',
        "<script>\n" + js + "\n</script>",
    )
    assert "<script src=" not in html
    dest = out / "TVPDC-alignment.html"
    dest.write_text(html)
    errors = []
    with sync_playwright() as p:
        b = browser(p)
        page = b.new_page(offline=True, viewport={"width": 1123, "height": 794})
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.emulate_media(media="print")
        page.set_content(html)
        page.wait_for_selector('body[data-ready="true"]')
        sections = page.evaluate("""() => [...document.querySelectorAll('section')].map(s=>({
           title:s.querySelector('h1').textContent,
           spare:Math.round(s.querySelector('footer').getBoundingClientRect().top
                 - s.querySelector('main').getBoundingClientRect().bottom),
           overflow:s.scrollHeight - s.clientHeight,
           wide:s.scrollWidth - s.clientWidth
        }))""")
        blob = page.pdf(prefer_css_page_size=True, tagged=True, print_background=True)
        print(sections)
        b.close()
    assert not errors, errors
    with pdf.open(stream=blob, filetype="pdf") as doc:
        assert len(doc) == len(sections) == 4, len(doc)
        doc.set_toc([[1, x["title"], i] for i, x in enumerate(sections, 1)])
        doc.set_metadata({})
        doc.set_metadata(
            {
                "title": "Thames Valley Park Data Centre · Geographical alignment",
                "author": "Independent site study",
            }
        )
        (out / "TVPDC-alignment.pdf").write_bytes(doc.tobytes(garbage=4, deflate=True, no_new_id=True))
    assert all(x["spare"] > 0 and not x["overflow"] and not x["wide"] for x in sections)
    print("Verified four print layouts, HTML and PDF in", out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, default=ROOT / ".work/dist")
    export(cli.parse_args().out)
