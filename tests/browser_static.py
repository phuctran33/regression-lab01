"""Validate the release artifact and Wildlife Editorial browser flows on a real URL."""
import argparse
import asyncio
import hashlib
import json
import time
from csv import DictReader
from io import StringIO
from pathlib import Path
from urllib.parse import unquote, urljoin

from playwright.async_api import async_playwright
from playwright.sync_api import expect, sync_playwright

from browser_recovery import record

ROOT = Path(__file__).resolve().parents[1]
CHART = ".pg-plot-stage svg[data-chart-ready]"
CSV = ".pg-answer .pg-export"
FIELDS = ("flipper_length_mm", "bill_length_mm", "bill_depth_mm")
MODELS = ("OLS", "M1", "M2", "M3", "M4")
INPUT = "[data-field={key}] input[type=text]"


def section(page, section_id):
    page.locator(f".pg-nav label:has(input[value={section_id}])").click()


def result(page):
    expect(page.locator(CSV)).to_be_visible()
    return record(page)


def plot(page):
    expect(page.locator(CHART)).to_be_visible()
    if page.locator(CSV).count():
        revision = page.locator(".pg-answer").get_attribute("data-prediction-revision")
        expect(page.locator(".pg-chart")).to_have_attribute("data-prediction-revision", revision)


def verify_artifacts(page, url, golden, sha):
    manifest = page.request.get(urljoin(url, "manifest.json")).json()
    if sha:
        assert manifest["sourceSHA"] == sha and not manifest["sourceDirty"]
    assert [len(manifest["splits"][name]["ids"]) for name in ("train", "proper", "calibration", "test")] == [273, 218, 55, 69]
    for split in manifest["splits"].values():
        raw = json.dumps(split["ids"], separators=(",", ":")).encode()
        assert hashlib.sha256(raw).hexdigest() == split["sha256"]
    location = urljoin(url, manifest["path"])
    for name, metadata in manifest["files"].items():
        response = page.request.get(urljoin(location, name))
        body = response.body()
        assert response.ok and len(body) == metadata["bytes"], name
        assert hashlib.sha256(body).hexdigest() == metadata["sha256"], name
    assert manifest["artifactSHA256"] == manifest["files"]["models.json"]["sha256"]
    assert manifest["evidenceSHA256"] == manifest["files"]["evidence.json"]["sha256"]
    assert page.request.get(urljoin(location, "manifest.json")).json() == manifest

    module = (ROOT / "tests/static_parity.mjs").read_text()
    verify = module.split("export function verify", 1)[1].split("\nif (typeof process", 1)[0]
    proof = page.evaluate("""async ({base, golden}) => {
        const {createEngine} = await import(base + 'inference.mjs');
        const model = await fetch(base + 'models.json').then(r => r.json());
        function verify""" + verify + """
        return verify(model, golden, createEngine);
    }""", {"base": location, "golden": golden})
    evidence = page.request.get(urljoin(location, "evidence.json")).json()
    comparison_bytes = (ROOT / "report/comparison.json").read_bytes()
    assert hashlib.sha256(comparison_bytes).hexdigest() == manifest["comparisonSHA256"]
    comparison = json.loads(comparison_bytes)
    assert evidence["calibratedFeatures"] == comparison["feature_selection"]["conformal"]["features"]
    expected_periods = [
        {"year": period["year"], "n": len(period["row_ids"]["test"]),
         "mae": {name: score["MAE (g)"] for name, score in period["benchmark"].items()}}
        for period in comparison["temporal_validation"]
    ]
    assert evidence["benchmark"]["temporal"] == expected_periods
    assert [row[0] for row in evidence["test"]] == golden["test"]["ids"]
    for name in MODELS:
        fit = evidence["statistics"]["conformal"][name]
        assert [row[0] for row in fit["calibration"]] == manifest["splits"]["calibration"]["ids"]
        for level in ("0.9", "0.95"):
            baseline = golden["intervals"][f"{name}/{level}"]
            assert fit["levels"][level]["outside"] == len(baseline["outside"])
            assert fit["levels"][level]["rank"] == (51 if level == "0.9" else 54)
            assert max(abs(pair[1] - exact) for pair, exact in zip(fit["calibration"], baseline["calibration"], strict=True)) <= 1e-6
    return manifest, proof


def verify_csv(row, golden, evidence):
    payload = {name: float(row[name]) if name in FIELDS else row[name] for name in golden["features"]}
    features = [payload[key] for key in golden["features"]]
    assert row["model"] in MODELS
    assert row["test_n"] == "69"
    mode = row["protocol"]
    assert row["train_n"] == ("273" if mode == "full" else "218")
    summary = evidence["statistics"][mode][row["model"]]
    for metric in ("MAE (g)", "RMSE (g)", "R²"):
        assert abs(float(row[metric]) - summary["metrics"][metric]) <= 1e-6
    fixture = golden["rows"].index(features) if features in golden["rows"] else None
    if fixture is not None:
        model = row["model"]
        if mode == "full":
            assert abs(float(row["prediction_g"]) - golden["expected"][mode][model][fixture]) <= 1e-6
            if model == "OLS":
                expected = golden["ols"][fixture]
                assert row["interval_type"] == "OLS classical PI"
                assert row["nominal_coverage"] == "0.95"
                for field, value in zip(("mean_ci_lower_g", "mean_ci_upper_g", "lower_g", "upper_g"), expected, strict=True):
                    assert abs(float(row[field]) - value) <= 1e-6
            else:
                assert row["interval_type"] == row["lower_g"] == row["upper_g"] == ""
        else:
            expected = golden["expected"][mode][model][row["nominal_coverage"]]
            assert row["interval_type"] == "split conformal"
            for key, field in (("point", "prediction_g"), ("low", "lower_g"), ("high", "upper_g")):
                assert abs(float(row[field]) - expected[key][fixture]) <= 1e-6
    if row["lower_g"]:
        assert abs(float(row["width_g"]) - (float(row["upper_g"]) - float(row["lower_g"]))) <= 1e-6


def check_full(page, url, golden, manifest, output, axe_file):
    evidence = page.request.get(urljoin(url, manifest["path"] + "evidence.json")).json()
    model, protocol, level = (page.locator("#pg-" + key) for key in ("model", "protocol", "level"))
    predict = page.locator(".pg-predict")
    assert result(page)["train_n"] == "218"
    accessibility = {}
    if axe_file:
        page.add_script_tag(path=str(axe_file))

    def axe(name):
        if not axe_file:
            return
        results = page.evaluate("""async () => {
          const r = await axe.run({runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21aa']}});
          return {version:r.testEngine.version, violations:r.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})),
            manual:r.incomplete.map(v=>v.id)};
        }""")
        accessibility[name] = results

    axe("opening")
    page.screenshot(path=output / "desktop.png")
    model.select_option("M3")
    expect(page.locator(CSV)).to_have_count(0)
    bill = page.locator(INPUT.format(key="bill_length_mm"))
    for spelling in ("", "44,7.0", "100", "44.77"):
        bill.fill(spelling)
        expect(bill).to_have_attribute("aria-invalid", "true")
        expect(predict).to_be_disabled()
        expect(page.locator(CSV)).to_have_count(0)
    for spelling in ("44,7", "44.7"):
        bill.fill(spelling)
        expect(bill).to_have_attribute("aria-invalid", "false")
        bill.press("Enter")
        assert float(result(page)["bill_length_mm"]) == 44.7
        plot(page)

    # All edits and submission in the same event loop task, before any scheduled plot.
    page.evaluate("""() => {
       const input = document.querySelector('[data-field=bill_length_mm] input');
       input.value = '45,2';
       input.dispatchEvent(new Event('input', {bubbles: true}));
       for (const [id,value] of [['pg-model','M2'],['pg-protocol','full'],['pg-model','M4'],
                                 ['pg-protocol','conformal'],['pg-level','0.9']]) {
         const field = document.getElementById(id);
         field.value = value;
         field.dispatchEvent(new Event('change', {bubbles:true}));
       }
       document.querySelector('.pg-predict').click();
    }""")
    row = result(page)
    assert row["model"] == "M4" and row["protocol"] == "conformal" and row["nominal_coverage"] == "0.9"
    assert float(row["bill_length_mm"]) == 45.2
    plot(page)
    assert "M4" in page.locator("#pg-status").inner_text()
    with page.expect_download() as pending:
        page.locator(CSV).click()
    download = pending.value
    assert download.suggested_filename == "palmer-M4.csv"
    assert download.path().read_bytes().startswith(b"\xef\xbb\xbf")
    assert b"45.2" in download.path().read_bytes()

    # Compare uploaded evidence to the original Python calculation in the visible verifier.
    section(page, "verify")
    for name in MODELS:
        model.select_option(name)
        for coverage in ("0.9", "0.95"):
            level.select_option(coverage)
            plot(page)
            expectations = golden["intervals"][f"{name}/{coverage}"]
            items = page.locator(".pg-chart option").all_text_contents()
            assert len(items) == 69
            assert [int(option.split("ID ", 1)[1].split(" ·", 1)[0]) for option in items] == expectations["ids"]
            assert [int(option.split("ID ", 1)[1].split(" ·", 1)[0])
                    for option in items if "× Ngoài khoảng" in option] == expectations["outside"]
            groups = page.locator(".pg-chart-caption details").filter(has=page.get_by_text("Theo loài", exact=True))
            names = {"Adélie": "Adelie"}
            observed = {}
            for group in groups.locator("tbody tr").all():
                species, fraction, _ = group.locator("td").all_text_contents()
                observed[names.get(species, species)] = [int(n) for n in fraction.split("/")]
            assert observed == expectations["groups"]
    page.locator(".pg-chart select").focus()
    page.keyboard.press("ArrowDown")
    expect(page.locator(".pg-tip")).to_contain_text("ID")
    page.locator(".pg-pin").click()
    expect(page.locator(".pg-pin")).to_have_attribute("aria-pressed", "true")
    page.locator(".pg-expand").click()
    expect(page.get_by_role("dialog")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator(".pg-expand")).to_be_focused()
    page.locator(".pg-reliability label:has(input[value=width])").click()
    plot(page)
    assert page.locator(".pg-chart option").count() == 10
    axe("coverage")
    section(page, "method")
    for coverage, rank in (("0.9", 51), ("0.95", 54)):
        level.select_option(coverage)
        plot(page)
        assert page.locator(".pg-chart option").count() == 55
        expect(page.locator(".pg-takeaway")).to_contain_text(f"hạng {rank}/55")
    axe("method")

    page.locator(".pg-reset").click()
    for mode in ("full", "conformal"):
        protocol.select_option(mode)
        for name in MODELS:
            model.select_option(name)
            predict.click()
            verify_csv(result(page), golden, evidence)
            plot(page)
    section(page, "compare")
    plot(page)
    assert page.locator(".pg-chart option").count() == 5
    protocol.select_option("full")
    plot(page)
    assert page.locator(".pg-chart option").count() == 4
    expect(page.get_by_text("Chỉ số test và MAE trung bình các fold")).to_be_visible()
    temporal = page.get_by_text("MAE (g) khi chỉ huấn luyện từ các năm trước", exact=True)
    expect(temporal).to_be_visible()
    temporal.click()
    expect(page.get_by_text("2009 · n=119", exact=True)).to_be_visible()
    page.locator(".pg-reset").click()
    page.locator(".pg-compare input").check()
    expect(page.locator(".pg-alternatives")).to_contain_text("M4")
    plot(page)
    expect(page.locator(CHART)).to_contain_text("M3 − OLS")
    page.locator("#pg-feature").select_option("species")
    plot(page)
    expect(page.locator(CHART)).to_contain_text("Gentoo")
    for figure, count in (("hist", 8), ("box", 3), ("actual", 69)):
        page.locator(f".pg-view-picker label:has(input[value={figure}])").click()
        plot(page)
        assert page.locator(".pg-chart option").count() == count
    return accessibility


def check_mobile(browser, url, output, axe_file):
    context = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                  device_scale_factor=2, reduced_motion="reduce")
    page = context.new_page()
    page.goto(url)
    plot(page)
    page.screenshot(path=output / "mobile.png")
    assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
    page.get_by_role("button", name="Quan sát Gentoo").tap()
    wing = page.locator(INPUT.format(key="flipper_length_mm"))
    wing.fill("197")
    wing.press("Enter")
    one = result(page)
    assert one["species"] == "Gentoo" and one["train_n"] == "218"
    assert "tập huấn luyện riêng" in one["warning"] and "Cánh bơi 197 mm" in one["warning"]
    expect(page.locator(".pg-answer h3")).to_be_focused()
    plot(page)
    expect(page.locator(".pg-answer h3")).to_be_focused()
    page.locator("#pg-protocol").select_option("full")
    page.locator(".pg-predict").tap()
    two = result(page)
    assert two["train_n"] == "273" and "toàn bộ tập huấn luyện" in two["warning"]
    page.locator(".pg-warning [data-edit-field=flipper_length_mm]").tap()
    expect(wing).to_be_focused()
    page.get_by_role("button", name="Xem trên sơ đồ · Chiều dài cánh bơi (mm)").tap()
    expect(page.locator('.pg-scene [data-measure=flipper_length_mm]')).to_be_focused()
    page.locator(".pg-chart").scroll_into_view_if_needed()
    plot(page)
    box = page.locator(".pg-plot-stage").bounding_box()
    halo = page.locator(".pg-halo").bounding_box()
    assert box and halo
    page.touchscreen.tap(halo["x"] + halo["width"] / 2, halo["y"] + halo["height"] / 2)
    expect(page.locator(".pg-pin")).to_have_attribute("aria-pressed", "true")
    page.screenshot(path=output / "mobile-warning.png", full_page=True)
    if axe_file:
        page.add_script_tag(path=str(axe_file))
        axe = page.evaluate("""async () => {
          const r=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}});
          return {version:r.testEngine.version, violations:r.violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})),
            manual:r.incomplete.map(v=>v.id)};
        }""")
    else:
        axe = {}
    context.set_offline(True)
    wing.fill("198")
    wing.press("Enter")
    assert float(result(page)["flipper_length_mm"]) == 198
    plot(page)
    section(page, "verify")
    page.locator(".pg-switch").click()
    plot(page)
    assert page.locator(".pg-chart option").count() == 69
    context.close()

    zoom = browser.new_page(viewport={"width": 1366, "height": 768})
    zoom.goto(url)
    plot(zoom)
    zoom.evaluate("document.body.style.zoom = '2'")
    expect(zoom.locator(".penguin-panel")).to_have_attribute("data-compact", "")
    assert zoom.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
    zoom.close()
    return {"gentoo_197": [one["warning"], two["warning"]], "offlinePrediction": True,
            "zoom200Percent": True, "reducedMotion": True, "touch": True, "axe": axe}


async def check_contexts(url, count, browser):
    async def one(index):
        context = await browser.new_context()
        try:
            page = await context.new_page()
            sockets, errors = [], []
            page.on("websocket", lambda event: sockets.append(event.url))
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("requestfailed", lambda req: errors.append(f"{req.url}: {req.failure}"))
            response = await page.goto(url)
            assert response and response.ok
            try:
                await page.locator(CSV).wait_for(timeout=20_000)
            except Exception as error:
                raise RuntimeError(f"Context {index}: {errors} · {await page.locator('.pg-summary').inner_text()}") from error
            value = str(195 + index)
            feature = page.locator(INPUT.format(key="flipper_length_mm"))
            await feature.fill(value)
            await feature.press("Enter")
            await page.locator(CSV).wait_for()
            measurements = await page.locator(CSV).get_attribute("href")
            await page.locator(CHART).wait_for()
            assert not sockets and measurements
            row = next(DictReader(StringIO(unquote(measurements.split(",", 1)[1]).lstrip("\ufeff"))))
            assert float(row["flipper_length_mm"]) == int(value)
            return float(row["prediction_g"])
        finally:
            await context.close()
    predictions = await asyncio.gather(*(one(index) for index in range(count)))
    assert len(set(predictions)) == count
    return predictions


async def concurrency(url):
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(channel="chromium")
        return {str(count): await check_contexts(url, count, browser) for count in (5, 10)}


def idle_check(browser, url, seconds):
    page = browser.new_page()
    page.goto(url)
    plot(page)
    started = time.monotonic()
    while time.monotonic() - started < seconds:
        time.sleep(min(30, seconds - (time.monotonic() - started)))
    wing = page.locator(INPUT.format(key="flipper_length_mm"))
    wing.fill("205")
    wing.press("Enter")
    assert float(result(page)["flipper_length_mm"]) == 205
    plot(page)
    return {"idleSeconds": round(time.monotonic() - started, 1), "afterIdlePrediction": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("golden", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--sha")
    parser.add_argument("--axe", type=Path)
    parser.add_argument("--idle", type=int, default=0)
    parser.add_argument("--idle-only", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    golden = json.loads(args.golden.read_text())
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium")
        if args.idle_only:
            idle = idle_check(browser, args.url, args.idle)
            (args.output / "idle.json").write_text(json.dumps(idle, indent=2) + "\n")
            return
        page = browser.new_page(viewport={"width": 1366, "height": 768}, accept_downloads=True)
        failures = []
        page.on("pageerror", lambda error: failures.append(str(error)))
        page.goto(args.url)
        plot(page)
        manifest, proof = verify_artifacts(page, args.url, golden, args.sha)
        print("Parity", proof["comparisons"], proof["maxErrorGram"], flush=True)
        desktop = check_full(page, args.url, golden, manifest, args.output, args.axe)
        mobile = check_mobile(browser, args.url, args.output, args.axe)
        assert not failures, failures
        browser_version = browser.version
    results = {"url": args.url, "sourceSHA": manifest["sourceSHA"], "release": manifest["release"],
               "chromium": browser_version, "parity": proof, "artifactFilesChecked": len(manifest["files"]),
               "desktopAxe": desktop, "mobile": mobile, "concurrency": asyncio.run(concurrency(args.url))}
    (args.output / "browser.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    for axe in [*desktop.values(), mobile["axe"]]:
        assert not axe.get("violations"), axe
    print(json.dumps(results, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
