"""Capture the same live Gentoo state and verify its warning with Playwright."""
import argparse
import json
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

if __package__:
    from .browser_prediction import capture_viewport
    from .browser_recovery import open_app, record
else:
    from browser_prediction import capture_viewport
    from browser_recovery import open_app, record


def exercise(page, url, evidence, axe, baseline=False):
    app = open_app(page, url)
    summary = app.locator(".pg-summary")
    warning = summary.locator(".pg-support-summary")
    spoken = summary.get_by_role("status")
    button = app.locator(".pg-predict")
    wing = app.locator("[data-field=flipper_length_mm] input[inputmode]")
    bill = app.locator("[data-field=bill_length_mm] input[inputmode]")
    app.get_by_role("button", name="Quan sát Gentoo").click()
    app.locator(".pg-framing").click()
    wing.focus()
    button.click()
    expect(app.locator(".pg-mass")).to_have_text("4.753,3 g", timeout=30_000)
    assert record(app)["flipper_length_mm"] == "197.0"
    brief = "Cánh bơi 197 mm nằm ngoài khoảng quan sát của Gentoo (203–230 mm)."
    if baseline:
        expect(warning).to_have_count(0)
        expect(spoken).not_to_contain_text("ngoài khoảng quan sát")
    else:
        expect(warning).to_contain_text(brief)
        expect(spoken).to_contain_text(brief)
        assert brief in record(app)["warning"]
    sizes = [(1366, 768), (1440, 900), (390, 844), (320, 720),
             (1280, 720), (768, 900), (430, 844), (844, 390)]
    for width, height in sizes:
        page.set_viewport_size({"width": width, "height": height})
        # Record the panel origin, plus the reading position on the short phone.
        capture_viewport(page, app, evidence / f"gentoo-{width}x{height}.png", app)
        if width == 390:
            capture_viewport(page, app, evidence / "gentoo-result-390x844.png", summary)
    app.locator(".pg-nav label").filter(has_text="So sánh mô hình").click()
    expect(app.locator(".pg-context")).to_be_visible(timeout=30_000)
    capture_viewport(page, app, evidence / "gentoo-analysis-844x390.png", app)
    if baseline:
        return
    expect(warning).to_contain_text(brief)
    page.set_viewport_size({"width": 390, "height": 470})
    warning.get_by_role("button", name="Chỉnh cánh bơi").press("Enter")
    expect(wing).to_be_focused()
    expect(wing).to_have_accessible_description(brief)
    # Short viewport approximates browser chrome plus a software keyboard.
    wing.fill("197,")
    expect(wing).to_have_attribute("aria-invalid", "true")
    expect(button).to_be_disabled()
    expect(wing).to_be_focused()
    expect(app.locator(".pg-field-error").filter(has_text="một dấu thập phân")).to_be_visible()
    expect(warning).to_have_count(0)

    wing.fill("197")
    bill.fill("37")
    expect(warning).to_contain_text("2 số đo nằm ngoài khoảng quan sát")
    expect(warning.get_by_role("button")).to_have_count(2)
    warning.get_by_role("button", name="Chỉnh dài mỏ").press("Space")
    expect(bill).to_be_focused()
    expect(bill).to_have_accessible_description(re.compile("Dài mỏ 37 mm nằm ngoài khoảng quan sát"))
    button.click()
    expect(spoken).to_contain_text("2 số đo nằm ngoài khoảng quan sát")
    assert "Dài mỏ 37 mm" in record(app)["warning"]

    bill.fill("44,5")
    wing.fill("207")
    expect(warning).to_have_count(0)
    expect(spoken).to_contain_text("không có cảnh báo ngoài phạm vi")
    button.click()
    expect(app.locator(".pg-mass")).to_have_text("4.878,8 g")
    assert record(app)["warning"] == ""
    app.locator(".pg-reset").click()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    expect(warning).to_have_count(0)

    app.get_by_role("button", name="Quan sát Gentoo").click()
    app.get_by_label("Chế độ", exact=True).select_option(label="Benchmark")
    button.click()
    expect(warning).to_contain_text("197 mm")
    assert "toàn bộ tập huấn luyện" in record(app)["warning"]
    if axe:
        page.add_script_tag(path=str(axe))
        results = {}
        for name, size in [("mobile-short", (390, 470)), ("desktop", (1366, 768))]:
            page.set_viewport_size(dict(zip(("width", "height"), size)))
            results[name] = app.evaluate("""async node => {
              const tags = ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'];
              const {violations, incomplete} = await axe.run(node, {runOnly:{type:'tag',values:tags}});
              return {violations:violations.map(e=>[e.id,e.nodes.map(n=>n.target)]),
                incomplete:incomplete.map(e=>[e.id,e.nodes.map(n=>n.target)])};
            }""")
            assert not results[name]["violations"], results[name]
        (evidence / "warning-axe.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print("Result and announcement warning, keyboard correction, invalid input, multiple warnings, reset and CSV passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--axe", type=Path)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768}, device_scale_factor=1,
                                has_touch=True, reduced_motion="reduce")
        print("Chromium", browser.version, flush=True)
        exercise(page, args.url, args.evidence, args.axe, args.baseline)
