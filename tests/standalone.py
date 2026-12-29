"""Open the standalone viewer directly from disk, with network access disabled."""

import argparse
import base64
import json
import re
import shutil
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def check(file, engine, graphics):
    resources = file.read_bytes().split(b'id="viewerFiles">', 1)[1].split(b'</script>', 1)[0]
    files = json.loads(resources)
    for name in ("thames-valley-blueprint.mp3", "synergy-in-motion-003352.mp3"):
        track = files["assets/" + name]
        assert track["type"] == "audio/mpeg"
        assert base64.b64decode(track["data"]) == (ROOT / "docs/assets" / name).read_bytes()
    del files, resources
    errors = []
    external = []
    async_font = 'async () => (await document.fonts.load("750 14px Manrope")).length > 0'
    with sync_playwright() as p:
        kind = getattr(p, engine)
        app = shutil.which("chromium") if engine == "chromium" else kind.executable_path
        args = ["--enable-unsafe-swiftshader"] if engine == "chromium" and graphics != "portable" else []
        browser = kind.launch(headless=True, executable_path=app, args=args)
        page = browser.new_page(viewport={"width": 955, "height": 641}, reduced_motion="reduce")
        page.set_default_timeout(45000 if graphics == "portable" else 180000)
        if graphics != "portable":
            expect.set_options(timeout=30000)
        # WebKit blocks even local files with the browser offline toggle.
        # Reject every network request individually in each engine.
        target = file.resolve().as_uri() + "?graphics=" + graphics
        if engine == "chromium":
            # Some managed Chromium installations prohibit file: navigation.
            # Hand it the same bytes in memory without starting a server.
            target = "http://127.0.0.1/TVPDC-viewer.html?graphics=" + graphics

        def intercept(route):
            if route.request.url.partition("?")[0] == target.partition("?")[0]:
                route.fulfill(body=file.read_bytes(), content_type="text/html")
            else:
                external.append(route.request.url[:200])
                route.abort()

        page.route(re.compile(r"^https?://"), intercept)
        page.add_init_script("""{
            const start=AudioBufferSourceNode.prototype.start;
            window.started=[];
            AudioBufferSourceNode.prototype.start=function(...args) {
                window.started.push(this.buffer);
                return start.apply(this,args);
            };
        }""")
        page.on("pageerror", lambda e: errors.append(str(e)[:200]))
        page.on(
            "console",
            lambda m: print(m.type, m.text[:180], flush=True) if m.type in ("error", "warning") else None,
        )
        page.goto(target)
        get = page.locator
        expect(get("#openMap")).to_be_visible(timeout=180000)
        assert page.evaluate(async_font)
        expect(get("#world")).to_be_visible()
        expect(get("#sceneLabel")).to_have_text("Illustrative · 33 kV · Vertical fins")
        expect(get("#mapFrame")).to_have_count(0)
        # The controls appear before requestAnimationFrame sizes the canvas.
        # WebKit can still report the initial 300 × 150 backing store here.
        page.wait_for_function("""() => {
            const c = document.querySelector('#world');
            return c.width > 300 && c.height > 200;
        }""")
        assert get("#world").evaluate("c=>Boolean(c.getContext('webgl2'))") == (graphics != "portable")
        print(engine, graphics, "· 3D loaded from the standalone HTML", flush=True)
        get("#explore").click()
        assert get("[data-view] img").evaluate_all("list=>list.every(i=>i.complete && i.naturalWidth>=240)")
        get('[data-view="corner"]').click()
        get('#before').click()
        expect(get("#sceneLabel")).to_have_text("Existing campus")
        assert not page.evaluate("started.length")
        get("#cinematic").click()
        page.wait_for_function("started.length===1 && started[0].duration>=45")
        page.keyboard.press("Escape")
        get('#explore').click()
        get('[data-view="building-3"]').click()
        assert page.url.endswith("#building-3")
        get("#mode").click()
        get("[data-light=mist]").click()
        get("#compare").click()
        get('[data-layout="kv132"]').click()
        get('[data-facade="louvres"]').click()
        expect(get("#sceneLabel")).to_contain_text("132 kV · Horizontal louvres")
        get("#openMap").click()
        frame = page.frame_locator("#mapFrame")
        expect(get("#mapWaiting")).to_be_hidden(timeout=25000)
        assert frame.locator("body").evaluate(async_font)
        expect(frame.locator('[data-voltage="132"]')).to_have_attribute("aria-pressed", "true")
        frame.locator("#inspect").click()
        frame.locator("#featureButtons button").filter(has_text="Data halls").first.click()
        frame.locator("#seeLocation").click()
        expect(get("#locationName")).to_contain_text("Data halls")
        expect(get("#mode")).to_have_attribute("data-setting", "mist")
        assert page.url.endswith("#location-kv132-halls")
        get("#openMap").click()
        expect(frame.locator("#detail")).to_be_visible()
        frame.locator("#backToScene").click()
        expect(get("#mapDialog")).to_be_hidden()
        print(engine, "· local map, plan choice and location jump passed", flush=True)
        get("#cinematic").click()
        page.wait_for_function("started.length===2 && started[1].duration>=45")
        assert page.evaluate("started[0]!==started[1]")
        page.wait_for_function(
            "document.querySelector('#filmLine b').style.transform.startsWith('scaleX(0.')"
        )
        page.keyboard.press("Escape")
        # On a short phone the complete second row of views and both
        # façade choices should fit without scrolling beneath the dock.
        page.set_viewport_size({"width": 568, "height": 270})
        for trigger, panel, choices, count in [
            ("#explore", "#explorer", "[data-view]", 9),
            ("#compare", "#comparison", "[data-facade]", 2),
        ]:
            get(trigger).click()
            expect(get(panel)).to_be_visible()
            expect(get(panel).locator(choices)).to_have_count(count)
            assert get(panel).evaluate(
                "el=>el.scrollHeight<=el.clientHeight+1 && el.scrollWidth<=el.clientWidth+1"
            ), panel
            page.keyboard.press("Escape")
        page.set_viewport_size({"width": 390, "height": 844})
        get("#home").click()
        expect(get('[data-view="campus"]')).to_have_attribute("aria-pressed", "true")
        page.add_init_script("Object.defineProperty(window,'DecompressionStream',{value:undefined})")
        page.reload()
        expect(get("#fallback")).to_be_visible(timeout=45000)
        expect(get("#mapFrame")).to_have_count(0)
        assert page.evaluate(async_font)
        page.keyboard.press("3")
        page.wait_for_function("document.querySelector('#poster').naturalWidth>0")
        get("#openMap").click()
        expect(get("#mapWaiting")).to_be_hidden(timeout=25000)
        expect(frame.locator("#backToScene")).to_contain_text("Back to views")
        assert frame.locator("body").evaluate(async_font)
        frame.locator("#backToScene").click()
        expect(get("#mapDialog")).to_be_hidden()
        plain = browser.new_page(java_script_enabled=False)
        plain.route(re.compile(r"^https?://"), intercept)
        plain.goto(target)
        expect(plain.locator("noscript img")).to_be_visible()
        assert plain.locator("noscript img").evaluate("img=>img.naturalWidth>0")
        plain.close()
        assert not external and not errors, (external, errors)
        print(engine, "· tour, stills, phone map and zero external requests passed")
        browser.close()


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("file", type=Path, nargs="?", default=ROOT / ".work" / "TVPDC-viewer.html")
    args.add_argument("--engine", choices=["chromium", "firefox", "webkit"], default="chromium")
    args.add_argument("--graphics", choices=["portable", "balanced", "high"], default="portable")
    opt = args.parse_args()
    check(opt.file, opt.engine, opt.graphics)
