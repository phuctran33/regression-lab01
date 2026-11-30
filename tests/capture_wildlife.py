"""Capture a fixed-viewport specimen matrix and all four chapters from a local Voilà session.

Run against both URLs with identical arguments and distinct output directories.
Each PNG has a JSON sidecar describing the actual UI and CSS viewport at capture.
"""
import argparse
import json
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

if __package__:
    from .browser_prediction import capture_viewport
else:
    from browser_prediction import capture_viewport


SIZES = ((1366, 768), (1440, 900), (390, 844), (320, 720), (1280, 720),
         (768, 900), (430, 844), (844, 390))
MEASURES = ("bill_length_mm", "bill_depth_mm", "flipper_length_mm")


def anatomy_geometry(atlas, plate):
    """Measure the displayed photograph, foreground UI and anatomical markers in CSS pixels."""
    return atlas.evaluate("""(node, plate) => {
        const svg = node.querySelector('svg'), habitat = svg.querySelector('.pg-habitat');
        const transform = habitat.getScreenCTM();
        function screen([x,y]) {
            const p = new DOMPoint(x,y).matrixTransform(transform);
            return [p.x,p.y];
        }
        function rect(element, text=false) {
            if (!element || !element.getClientRects().length) return null;
            const range = document.createRange();
            if (text) range.selectNodeContents(element);
            const r = (text ? range : element).getBoundingClientRect();
            return [r.left,r.top,r.right,r.bottom];
        }
        const rectangles = {};
        for (const selector of ['.pg-species-choices button','.pg-taxonomy strong','.pg-taxonomy i',
                '.pg-framing','.pg-source','.pg-anatomy-note','.pg-optics .pg-lens-ring',
                '.pg-chosen text']) {
            node.querySelectorAll(selector).forEach((element,i) => {
                if (getComputedStyle(element).visibility === 'hidden') return;
                const bounds = rect(element, /strong| i$/.test(selector));
                if (bounds) rectangles[selector+' '+i] = bounds;
            });
        }
        // Readout text overlays the photograph on wide screens. Measure its ink
        // bounds separately from the empty space inside its layout columns.
        const section = node.closest('.pg-field');
        for (const selector of ['.pg-point h3','.pg-mass','.pg-bounds','.pg-scale',
                '.pg-evidence dt','.pg-evidence dd','.pg-reading summary','.pg-export']) {
            section.querySelectorAll(selector).forEach((element,i) => {
                const bounds = rect(element, true);
                if (bounds) rectangles[selector+' '+i] = bounds;
            });
        }
        const landmarks = {eye:screen(plate.eye), billTip:screen(plate.bill[1])};
        const stroke = node.querySelector('.pg-chosen .pg-dimension');
        const at = fraction => {
            const p=stroke.getPointAtLength(stroke.getTotalLength()*fraction).matrixTransform(stroke.getScreenCTM());
            return [p.x,p.y];
        };
        // A portrait can legitimately crop off the selected wing. Its old SVG path
        // is retained for the next full-body view, where it becomes visible again.
        const measureVisible = getComputedStyle(stroke).visibility !== 'hidden';
        const endpoints = measureVisible ? {measureStart:at(0), measureMid:at(.5), measureEnd:at(1)} : {};
        const collisions = [];
        for (const [key,point] of Object.entries({...landmarks, ...endpoints})) {
            for (const [name,[x,y,r,b]] of Object.entries(rectangles)) {
                if (point[0]>=x && point[0]<=r && point[1]>=y && point[1]<=b) collisions.push([key,name]);
            }
        }
        const targets = [...node.querySelectorAll('.pg-target,button,.pg-credit a')].map(element => ({
            name:element.closest('svg [data-measure]')?.dataset.measure || element.textContent,
            bounds:rect(element)
        }));
        return {landmarks, measureVisible, aperture:rect(svg), specimenTop:screen(plate.extent.slice(0,2))[1],
                specimenBottom:screen(plate.extent.slice(2))[1], rectangles, collisions, targets};
    }""", plate)


def capture(url, output):
    plates = json.loads((Path(__file__).resolve().parents[1] / "source/ui/wildlife/collection.json").read_text())
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium")
        try:
            page = browser.new_page(viewport={"width": 1366, "height": 768}, device_scale_factor=1,
                                    reduced_motion="reduce", has_touch=True)
            page.goto(url, wait_until="commit", timeout=180_000)
            app = page.locator(".penguin-panel")
            mast, atlas = app.locator(".pg-mast"), app.locator(".pg-atlas")
            mass = app.locator(".pg-mass")
            expect(mass).to_have_text("3.571,7 g", timeout=180_000)
            page.evaluate("document.fonts.ready")

            def resize(width, height):
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_function("e => e.scrollWidth <= e.clientWidth + 1", arg=app.element_handle())

            def record(name, anchor=mast):
                size = page.viewport_size
                path = output / f"{size['width']}x{size['height']}-{name}.png"
                capture_viewport(page, app, path, anchor)

            for width, height in SIZES:
                resize(width, height)
                record("opening")
            geometry = {}
            for width, height in ((1366,768), (390,844), (320,720), (430,844)):
                resize(width, height)
                names = plates if width in (1366, 390) else ("Gentoo",)
                for species in names:
                    app.locator(f'.pg-species-choices button[data-species="{species}"]').click()
                    expect(atlas).to_have_attribute("data-species", species)
                    app.get_by_role("button", name="Dự đoán", exact=True).click()
                    expect(mass).to_be_visible()
                    for key in MEASURES:
                        field = app.locator(f'[data-field="{key}"] input[inputmode]')
                        field.focus()
                        expect(app).to_have_attribute("data-measure", key)
                        for frame in ("body", "encounter"):
                            if atlas.get_attribute("data-frame") != frame:
                                atlas.locator(".pg-framing").click()
                            expect(atlas).to_have_attribute("data-frame", frame)
                            name = f"{species}-{frame}-{key}"
                            record(name)
                            geometry[f"{width}x{height}-{name}"] = anatomy_geometry(atlas, plates[species])
            (output / "geometry.json").write_text(json.dumps(geometry, ensure_ascii=False, indent=2) + "\n")
            resize(1366, 768)
            app.get_by_role("button", name="Đặt lại").click()
            expect(mass).to_have_text("3.571,7 g")
            sections = (("compare", "Conformal 95%"), ("verify", "67/69"), ("method", "hạng 54/55"))
            for section, pattern in sections:
                app.locator(f'.pg-nav label:has(input[value="{section}"])').click()
                expect(app.locator(".pg-chart img")).to_have_attribute("alt", re.compile(pattern), timeout=30_000)
                for width, height in ((1366, 768), (390, 844), (320, 720)):
                    resize(width, height)
                    record(section)
                resize(1366, 768)
            print(f"{len(geometry)} geometries and {len(list(output.glob('*.png')))} viewport captures in {output}")
        finally:
            browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Running local Voilà application")
    parser.add_argument("output", type=Path, help="Directory for PNGs, state files and landmark geometry")
    args = parser.parse_args()
    capture(args.url, args.output)
