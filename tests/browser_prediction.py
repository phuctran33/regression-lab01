"""Optional browser acceptance check for section 5 in a running local JupyterLab."""
import argparse
import csv
import json
import time
from urllib.parse import unquote, urlparse
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright

if __package__:
    from .browser_measurement import check_measurement_consistency
else:
    from browser_measurement import check_measurement_consistency


def capture_viewport(page, app, path, anchor=None):
    """Capture the browser viewport and its live state without changing the layout height."""
    if anchor is not None:
        anchor.evaluate("node => node.scrollIntoView({block:'start', behavior:'instant'})")
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    path.parent.mkdir(parents=True, exist_ok=True)
    state = app.evaluate("""node => {
        const one = selector => node.querySelector(selector);
        const atlas = one('.pg-atlas');
        const chart = one('.pg-chart');
        const text = selector => one(selector)?.textContent.trim() || null;
        const pairs = (elements, values) => Object.fromEntries(Array.from(elements, values));
        return {
            viewport: {width: innerWidth, height: innerHeight}, deviceScaleFactor: devicePixelRatio,
            scroll: {x: scrollX, y: scrollY}, panelTop: Math.round(node.getBoundingClientRect().top),
            section: one('.pg-nav input:checked')?.value, species: atlas?.dataset.species,
            frame: atlas?.dataset.frame, activeMeasurement: node.dataset.measure,
            measurements: pairs(node.querySelectorAll('[data-field]'), field => [
                field.dataset.field, field.querySelector('input[inputmode]').value]),
            controls: pairs(node.querySelectorAll('.widget-dropdown select'), select => [
                select.labels[0]?.textContent.trim() || select.getAttribute('aria-label'),
                select.selectedOptions[0]?.text ?? null]),
            renderedControls: Array.from(node.querySelectorAll('.widget-dropdown select'))
                .filter(select => select.getClientRects().length && getComputedStyle(select).visibility !== 'hidden')
                .map(select => select.labels[0]?.textContent.trim() || select.getAttribute('aria-label')),
            protocolIntervalNote: one('.pg-fixed-level')?.getClientRects().length ? text('.pg-fixed-level') : null,
            disclosures: pairs(node.querySelectorAll('details'), details => [
                details.querySelector('summary')?.textContent.trim(), details.open]),
            predictedMass: text('.pg-mass'), interval: text('.pg-bounds'),
            supportWarning: text('.pg-support-summary p'), notice: text('.pg-notice p'),
            focused: document.activeElement?.closest('[data-field]')?.dataset.field || null,
            scrollContainers: [...new Set([node, ...ancestors(node)])]
                .filter(parent => parent.scrollTop || parent.scrollLeft)
                .map(parent => ({className: parent.className, x:parent.scrollLeft,y:parent.scrollTop})),
            chart: chart?.querySelector('img')?.alt || null,
            inspectedPoint: chart?.querySelector('select')?.selectedOptions[0]?.text || null,
            pinned: chart?.querySelector('.pg-pin')?.getAttribute('aria-pressed') === 'true',
            dialogOpen: Boolean(chart?.querySelector('dialog[open]'))
        };
        function* ancestors(element) {
            for (let p = element.parentElement; p && p !== document.body; p = p.parentElement) yield p;
        }
    }""")
    page.screenshot(path=path, full_page=False, scale="css")
    path.with_suffix(".json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return state


def exercise(page, url, axe_path, evidence_dir=None, presentation=False, touch=False):
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    external = []
    if presentation:
        def offline(route):
            if urlparse(route.request.url).netloc not in ("", urlparse(url).netloc) and not route.request.url.startswith("blob:"):
                external.append(route.request.url)
                route.abort()
            else:
                route.continue_()
        page.route("**/*", offline)
    start = time.monotonic()
    page.goto(url, wait_until="commit", timeout=180_000)
    if not presentation:
        path = unquote(urlparse(url).path.split("/tree/", 1)[1])
        page.wait_for_function("() => !!window.jupyterapp", timeout=120_000)
        page.evaluate("""async path => {
            const app = window.jupyterapp;
            await app.restored;
            await app.commands.execute('docmanager:open', {path});
        }""", path)
        page.wait_for_function("""path => {
            const w = window.jupyterapp?.shell.currentWidget;
            return w?.context?.path === path &&
                   w.sessionContext?.session?.kernel?.connectionStatus === 'connected';
        }""", arg=path, timeout=120_000)
        page.evaluate("""async () => {
            const app = window.jupyterapp, w = app.shell.currentWidget;
            await w.context.ready;
            await w.sessionContext.ready;
            await w.sessionContext.session.kernel.info;
            await app.commands.execute('apputils:change-theme', {theme:'JupyterLab Light'});
            app.shell.collapseLeft();
            await app.commands.execute('notebook:run-all-cells');
            const i = w.content.widgets.findIndex(cell => cell.model.sharedModel.getSource().includes('display(prediction_app.panel)'));
            if (i < 0) throw new Error('Missing prediction application cell');
            await w.content.scrollToItem(i);
        }""")
    app = page.get_by_role("region", name="Dự đoán khối lượng chim cánh cụt")
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g", timeout=120_000)
    expect(app.locator(".pg-bounds")).to_have_text("2.935,5–4.208,0 g")
    print("Open to first prediction (s)", round(time.monotonic()-start,2))
    page.add_script_tag(path=str(axe_path))

    def audit(state):
        findings = app.evaluate("""async node => {
            const tags = ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'];
            const r = await axe.run(node, {runOnly:{type:'tag',values:tags}});
            return {violations:r.violations.map(x=>[x.id,x.nodes.map(n=>n.target)]),
                    incomplete:r.incomplete.map(x=>[x.id,x.nodes.map(n=>n.target)])};
        }""")
        print(state, findings)
        assert not findings["violations"], findings

    button = app.get_by_role("button", name="Dự đoán", exact=True)
    result = app.locator(".pg-answer")
    plot = app.locator(".pg-chart img")
    caption = app.locator(".pg-caption")
    def pick(title):
        return app.get_by_label(title, exact=True)

    nav = app.get_by_role("group", name="Không gian phân tích")
    field = app.locator(".pg-measure input[inputmode=decimal]").first
    expect.set_options(timeout=12000)

    def shot(key, element=None):
        if evidence_dir is not None:
            capture_viewport(page, app, evidence_dir / (key + ".png"), app if element is None else element)

    def all_sizes():
        current = page.viewport_size
        for w,h in ((1920,1080),(1440,900),(1366,768),(1280,720),(768,900),(430,844),(390,844),(320,720)):
            viewport_check(w,h)
        page.set_viewport_size(current)

    def show(group, title, expected):
        group.locator("label").filter(has_text=re.compile("^" + re.escape(title) + "$")).click()
        expect(plot).to_have_attribute("alt", re.compile(expected))
        all_sizes()

    def predict():
        button.click()
        expect(result).to_be_visible()
        expect(button).to_be_enabled()

    def select(label, index):
        pick(label).select_option(index=index)
        expect(result).to_have_count(0)
        predict()

    def rows():
        details = caption.locator("details").filter(has=page.locator("table")).first
        if not details.evaluate("node => node.open"):
            details.locator("summary").click()
        return details.locator("tbody tr")

    def viewport_check(width, height):
        page.set_viewport_size({"width": width, "height": height})
        page.wait_for_timeout(150)
        assert app.evaluate("node => node.scrollWidth <= node.clientWidth + 1"), width

    atlas = app.locator(".pg-atlas")
    expect(atlas).to_have_attribute("data-frame", "encounter")
    first_plate = atlas.locator(".pg-scene image").get_attribute("href")
    photograph = atlas.locator(".pg-habitat")
    opening = photograph.get_attribute("transform")
    atlas.get_by_role("button", name="Đo trên toàn thân").click()
    expect(atlas).to_have_attribute("data-frame", "body")
    assert atlas.locator(".pg-scene image").get_attribute("href") == first_plate
    expect(photograph).not_to_have_attribute("transform", opening)
    expect(atlas.locator(".pg-optics")).to_be_visible()
    atlas.get_by_role("button", name="Xem chân dung").click()
    expect(atlas).to_have_attribute("data-frame", "encounter")
    audit("desktop")
    shot("prediction-dashboard")
    for width,height in ((1920,1080),(1440,900),(1366,768),(1280,720)):
        viewport_check(width,height)
        app.evaluate("node => node.scrollIntoView({block:'start'})")
        page.wait_for_timeout(200)
        print("viewport",width,height,"button",button.bounding_box(),"result",app.locator(".pg-mass").bounding_box())
        # Voilà owns the viewport. JupyterLab also reserves its menus, notebook toolbar and cell gutter.
        top = 0 if presentation else app.bounding_box()["y"]
        for target in (button, app.locator(".pg-mass"), pick("Chọn cá thể mẫu"), app.locator(".pg-atlas svg")):
            box = target.bounding_box()
            assert 0 <= box["y"]-top and box["y"]-top+box["height"] <= height, (width,height,box,top)
        if evidence_dir:
            capture_viewport(page, app, evidence_dir / f"viewport-{width}.png")
    if presentation:
        for width in (320, 390, 430):
            viewport_check(width,844)
            app.locator(".pg-heading").evaluate("header => header.scrollIntoView({block:'start'})")
            pos = pick("Chọn cá thể mẫu").bounding_box()
            assert 0 <= pos["y"] <= 844-pos["height"], pos
            scene = app.locator(".pg-atlas")
            assert scene.locator("image").get_attribute("href").startswith("data:image/webp;base64,")
            portraits = scene.get_by_role("group", name="Chọn loài để quan sát")
            expect(portraits.get_by_role("button")).to_have_count(3)
            for species, title in (("Gentoo", "Gentoo"), ("Chinstrap", "Chinstrap"), ("Adelie", "Adélie")):
                choice = portraits.get_by_role("button", name="Quan sát " + title)
                expect(choice.locator("img")).to_have_js_property("complete", True)
                assert choice.locator("img").evaluate("img => img.naturalWidth") > 0
                choice.click()
                expect(scene).to_have_attribute("data-species", species)
                expect(choice).to_have_attribute("aria-pressed", "true")
                expect(pick("Loài")).to_have_value(species)
                if width == 390:
                    for key in ("bill_length_mm", "bill_depth_mm", "flipper_length_mm"):
                        entry = app.locator(f'[data-field="{key}"] input[inputmode=decimal]')
                        entry.focus()
                        marker = scene.locator(f'[data-measure="{key}"]')
                        expect(marker.locator(".pg-annotation")).to_be_visible()
                        expect(marker.locator(".pg-annotation")).to_have_text(entry.input_value() + " mm")
            mark = scene.locator('[data-measure="bill_depth_mm"]')
            mark.locator(".pg-target").click()
            expect(app.locator('[data-field="bill_depth_mm"] input[inputmode=decimal]')).to_be_focused()
            expect(scene.locator(".pg-optics")).to_be_visible()
    viewport_check(1440,900)
    atlas = app.locator(".pg-atlas")
    expect(atlas).to_have_attribute("data-species","Adelie")
    for i in (1,2,0):
        pick("Loài").select_option(index=i)
        expect(atlas).to_have_attribute("data-species",pick("Loài").input_value())
    for key in ("bill_length_mm","bill_depth_mm","flipper_length_mm"):
        selected_field=app.locator(f'[data-field="{key}"] input[inputmode=decimal]')
        selected_field.focus()
        mark=atlas.locator(f'[data-measure="{key}"]')
        expect(mark).to_have_class(re.compile("pg-chosen"))
        mark.focus()
        mark.press("Enter")
        expect(selected_field).to_be_focused()
        if touch:
            mark.locator(".pg-target").tap()
            expect(selected_field).to_be_focused()
    species_choice = atlas.get_by_role("button", name="Quan sát Gentoo")
    species_choice.focus()
    species_choice.press("Enter")
    expect(atlas).to_have_attribute("data-species","Gentoo")
    app.locator('[data-field="bill_depth_mm"] label').hover()
    expect(atlas.locator(".pg-chosen")).to_have_attribute("data-measure","bill_depth_mm")
    shot("anatomy",atlas)
    app.get_by_role("button",name="Đặt lại").click()
    expect(result).to_contain_text("3.571,7 g")
    export=app.get_by_role("link",name="Tải CSV")
    with page.expect_download() as saving:
        export.click()
    with open(saving.value.path(), encoding="utf-8-sig", newline="") as stream:
        row=next(csv.DictReader(stream))
    assert row["species"]=="Adelie" and row["protocol"]=="conformal" and row["model"]=="OLS"
    assert abs(float(row["prediction_g"])-3571.7)<.1 and abs(float(row["lower_g"])-2935.5)<.1
    assert abs(float(row["empirical_coverage"])-67/69)<1e-9
    check_measurement_consistency(page, app)
    bill = app.locator('[data-field="bill_length_mm"] input[inputmode=decimal]')
    for bad in ("", "44x", "44,7.2", "99", "44,73"):
        bill.fill(bad)
        expect(bill).to_have_value(bad)
        expect(bill).to_have_attribute("aria-invalid", "true")
        expect(button).to_be_disabled()
        expect(export).to_have_count(0)
    clipboard = page.context.browser.browser_type.name == "chromium"
    if clipboard:
        page.context.grant_permissions(["clipboard-read", "clipboard-write"], origin=urlparse(url).scheme+"://"+urlparse(url).netloc)
    for how in (("type", "paste") if clipboard else ("type",)):
        for spelling in ("44,7", "44.7"):
            bill.fill("")
            if how == "type":
                bill.press_sequentially(spelling, delay=45)
            else:
                page.evaluate("s => navigator.clipboard.writeText(s)", spelling)
                bill.press("Meta+v" if page.evaluate("navigator.platform").startswith("Mac") else "Control+v")
            expect(bill).to_have_value(spelling)
            expect(app.locator('[data-field="bill_length_mm"] [type=range]')).to_have_value("44.7")
            predict()
            with page.expect_download() as saving:
                export.click()
            with open(saving.value.path(),encoding="utf-8-sig",newline="") as stream:
                record, = csv.DictReader(stream)
            assert record["species"] == "Adelie" and record["protocol"] == "conformal" and record["model"] == "OLS"
            assert float(record["bill_length_mm"]) == 44.7
            # Independent proper-train OLS and its .95 radius, with other fields at their defaults.
            for key, expected in (("prediction_g",3574.18144), ("lower_g",2937.89189), ("upper_g",4210.47099)):
                assert abs(float(record[key])-expected)<1e-4, (how,spelling,key,record)
    app.get_by_role("button",name="Đặt lại").click()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    field.fill("197")
    expect(export).to_be_visible()
    field.fill("196")
    expect(export).to_have_count(0)
    button.click()
    field.fill("198")
    expect(export).to_have_count(0)
    expect(result).to_have_count(0)
    predict()
    with page.expect_download() as saving:
        export.click()
    with open(saving.value.path(), encoding="utf-8-sig", newline="") as stream:
        newest, = csv.DictReader(stream)
    assert float(newest["flipper_length_mm"]) == 198
    app.get_by_role("button",name="Đặt lại").click()
    expect(result).to_contain_text("3.571,7 g")
    full=app.get_by_role("button",name="Toàn màn hình",exact=True)
    if full.count():
        full.click()
        page.wait_for_function("document.fullscreenElement?.classList.contains('penguin-panel')")
        app.get_by_role("button", name="Thoát toàn màn hình").click()
        page.wait_for_function("!document.fullscreenElement")
        expect(full).to_be_focused()
    if presentation:
        assert page.locator(".jp-CodeCell .jp-InputArea-editor:visible").count()==0
        if evidence_dir:
            capture_viewport(page, app, evidence_dir / "presentation.png")
    preset = pick("Chọn cá thể mẫu")
    preset.select_option(index=2)
    preset.select_option(index=3)
    predict()
    expect(app.locator(".pg-point")).to_contain_text("Gentoo")
    for i in range(1,preset.locator("option").count()):
        select("Chọn cá thể mẫu",i)
        plate_name = app.locator(".pg-taxonomy strong").inner_text()
        expect(app.locator(".pg-point")).to_contain_text(plate_name)
    app.get_by_role("button",name="Đặt lại").click()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    # The displayed control, spoken interval, and downloaded record follow the
    # current prediction protocol even when the saved conformal target differs.
    for level_index, percent in enumerate((90, 95)):
        if level_index == 0:
            select("Mức bao phủ", level_index)
        select("Chế độ", 1)
        expect(pick("Mức bao phủ")).to_be_hidden()
        expect(app.locator(".pg-fixed-level")).to_have_text(re.compile("95% cố định"))
        expect(app.locator(".pg-summary [role=status]")).to_contain_text("PI 95%")
        with page.expect_download() as saving:
            export.click()
        with open(saving.value.path(), encoding="utf-8-sig", newline="") as stream:
            classical, = csv.DictReader(stream)
        assert (classical["interval_type"], classical["nominal_coverage"]) == ("OLS classical PI", "0.95")
        select("Mô hình", 2)
        expect(app.locator(".pg-interval-control")).to_be_hidden()
        expect(result.locator(".pg-band")).to_have_count(0)
        expect(app.locator(".pg-summary [role=status]")).to_contain_text("dự đoán điểm")
        with page.expect_download() as saving:
            export.click()
        with open(saving.value.path(), encoding="utf-8-sig", newline="") as stream:
            point_only, = csv.DictReader(stream)
        assert all(point_only[k] == "" for k in ("nominal_coverage", "interval_type", "lower_g", "upper_g"))
        select("Chế độ", 0)
        expect(pick("Mức bao phủ")).to_have_value(f"{percent}%")
        expect(result.locator(".pg-band")).to_contain_text(f"{percent}%")
        with page.expect_download() as saving:
            export.click()
        with open(saving.value.path(), encoding="utf-8-sig", newline="") as stream:
            restored, = csv.DictReader(stream)
        assert (restored["model"], restored["interval_type"], float(restored["nominal_coverage"])) == (
            "M2", "split conformal", percent / 100)
        app.get_by_role("button",name="Đặt lại").click()
        expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    for index, model in enumerate(("OLS", "M1", "M2", "M3", "M4")):
        if index:
            select("Mô hình", index)
        for level_index, percent in enumerate((90, 95)):
            select("Mức bao phủ", level_index)
            expect(result).to_contain_text(model + " ·")
            expect(result.locator(".pg-band")).to_contain_text(f"{percent}%")
            expect(result.locator(".pg-evidence")).to_contain_text("/69")
    for measurement in app.locator(".pg-measure").all():
        measurement.locator("input[inputmode]").focus()
        slider = app.get_by_role("slider")
        expect(slider).to_have_count(1)
        assert abs(slider.bounding_box()["width"] - app.locator(".pg-calipers").bounding_box()["width"]) < 2
        slider.focus()
        slider.press("ArrowRight")
        expect(result).to_have_count(0)
        predict()
    field.fill("999")
    expect(button).to_be_disabled()
    expect(field).to_have_attribute("aria-invalid","true")
    audit("invalid")
    shot("input-error")
    app.get_by_role("button",name="Đặt lại").click()
    expect(field).to_have_value("197")
    expect(button).to_be_enabled()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    field.fill("190")
    expect(result).to_have_count(0)
    predict()
    select("Loài",2)
    expect(app.locator(".pg-warning")).to_contain_text("Gentoo")
    warning = app.locator(".pg-warning")
    expect(warning).to_contain_text("190 mm")
    expect(warning).to_contain_text("203–230 mm")
    row = warning.locator('[data-edit-field="flipper_length_mm"]')
    row.click()
    expect(field).to_be_focused()
    nav.locator('label:has(input[value="compare"])').click()
    expect(app.locator(".pg-page-compare")).to_be_visible()
    row.click()
    expect(field).to_be_focused()
    expect(field).to_have_value("190")
    select("Giới tính",1)
    app.get_by_role("checkbox").check()
    expect(result).to_contain_text("Cùng đầu vào")
    pick("Biến trên biểu đồ").select_option(index=4)
    expect(plot).to_have_attribute("alt",re.compile("Giới tính"))
    app.get_by_role("checkbox").uncheck()
    expect(result).not_to_contain_text("Cùng đầu vào")
    app.get_by_role("button",name="Đặt lại").click()
    expect(result).to_contain_text("3.571,7 g")

    show(nav,"So sánh mô hình","Conformal 95%")
    expect(rows()).to_have_count(5)
    expect(rows().first).to_contain_text("2.935,5")
    expect(rows().first).to_contain_text("1.272,6")
    viewport_check(390,844)
    toggle = app.get_by_role("button", name="Mô hình và mức bao phủ")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(pick("Mô hình")).to_be_hidden()
    toggle.click()
    expect(pick("Mô hình")).to_be_visible()
    toggle.click()
    viewport_check(1440,900)
    audit("intervals")
    shot("interval-comparison")
    select("Mức bao phủ",0)
    expect(rows().first).to_contain_text("1.164,9")
    select("Mô hình",2)
    show(nav,"Kiểm chứng khoảng","M2 · mục tiêu 90%")
    inspector=app.get_by_label("Điểm dữ liệu",exact=True)
    expect(inspector.locator("option")).to_have_count(69)
    checked = rows()
    expect(checked).to_have_count(69)
    assert checked.locator("td:last-child").all_inner_texts().count("Ngoài")==7
    expect(app.locator(".pg-takeaway")).to_contain_text("62/69 trong khoảng · 7 ngoài khoảng")
    idx=checked.locator("td:last-child").all_inner_texts().index("Ngoài")
    expected_id=checked.nth(idx).locator("td").first.inner_text()
    inspector.select_option(index=idx)
    expect(app.locator(".pg-tip")).to_contain_text("Ngoài khoảng")
    expect(app.locator(".pg-tip dt")).to_have_text(
        ["Thực tế", "Dự đoán", "Sai số tuyệt đối", "Cận dưới", "Cận trên", "Phần dư"]
    )
    expect(app.locator(".pg-tip dd")).to_have_count(6)
    expect(inspector.locator("option:checked")).to_contain_text("ID "+expected_id)
    stage = app.locator(".pg-plot-stage")
    coords = app.locator(".pg-halo").evaluate("""e => ({
        x: e.parentElement.clientWidth * parseFloat(e.style.left) / 100,
        y: e.parentElement.clientHeight * parseFloat(e.style.top) / 100
    })""")
    inspector.select_option(index=(idx+1)%69)
    stage.hover(position=coords)
    expect(inspector.locator("option:checked")).to_contain_text("ID "+expected_id)
    expect(stage.locator(".pg-point-tag")).to_contain_text("ID "+expected_id)
    if touch:
        inspector.select_option(index=(idx+1)%69)
        stage.tap(position=coords)
        expect(inspector.locator("option:checked")).to_contain_text("ID "+expected_id)
        expect(app.get_by_role("button", name="Bỏ ghim")).to_have_attribute("aria-pressed","true")
        stage.hover(position={"x":4,"y":4})
        expect(inspector.locator("option:checked")).to_contain_text("ID "+expected_id)
        app.get_by_role("button",name="Bỏ ghim").click()
    audit("test-intervals")
    caption.locator("summary").first.click()
    shot("test-intervals")
    shot("test-plot", app.locator(".pg-view"))
    stage.hover(position=coords)
    shot("point-inspector", app.locator(".pg-chart"))
    expand=app.get_by_role("button",name="Mở rộng biểu đồ")
    original_width = stage.bounding_box()["width"]
    expand.click()
    dialog=page.get_by_role("dialog",name="Biểu đồ mở rộng")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role("heading")).to_have_text("Khoảng dự đoán trên tập test")
    expect(dialog.get_by_role("button",name="Đóng biểu đồ")).to_be_focused()
    assert dialog.locator(".pg-plot-stage").bounding_box()["width"] > original_width
    page.keyboard.press("Tab")
    assert dialog.evaluate("d=>d.contains(document.activeElement)")
    expect(dialog.locator(".pg-tip")).to_contain_text("Ngoài khoảng")
    audit("expanded")
    if evidence_dir:
        capture_viewport(page, app, evidence_dir / "expanded.png")
    page.keyboard.press("Escape")
    expect(dialog).not_to_be_visible()
    expect(expand).to_be_focused()
    expect(inspector.locator("option:checked")).to_contain_text("ID "+expected_id)
    help_box = caption.locator(".pg-help")
    help_box.locator("summary").press("Enter")
    expect(help_box).to_contain_text("tỷ lệ khối lượng thật")
    help_box.locator("summary").press("Enter")
    checks=app.get_by_role("group",name="Kiểm chứng khoảng",exact=True)
    show(checks,"Bao phủ và độ rộng","M2: từ 90% lên 95%")
    expect(rows()).to_have_count(10)
    expect(app.locator(".pg-takeaway")).to_contain_text("7 và 1")
    audit("coverage-width")
    shot("coverage-width")
    show(nav,"Phương pháp","hạng 51/55")
    select("Mức bao phủ",1)
    expect(app.locator(".pg-takeaway")).to_contain_text("hạng 54/55")
    expect(app.locator(".pg-stages")).to_contain_text("218 huấn luyện")
    expect(app.locator(".pg-split")).to_contain_text("342 cá thể có nhãn")
    expect(app.locator(".pg-calibrate li")).to_have_count(5)
    expect(rows()).to_have_count(55)
    caption.locator("summary").first.click()
    glossary=app.get_by_text("Tra cứu thuật ngữ thống kê",exact=True)
    glossary.focus()
    glossary.press("Enter")
    expect(app.locator(".pg-glossary dt")).to_have_count(18)
    audit("method")
    glossary.press("Enter")
    shot("method")
    show(nav,"So sánh mô hình","Conformal 95%")
    pick("Chế độ").select_option(index=1)
    button.click()
    expect(result.locator("h3")).to_contain_text("Benchmark")
    expect(plot).to_have_attribute("alt",re.compile("4/4 khoảng bootstrap"))
    expect(rows()).to_have_count(5)
    expect(rows().first).to_contain_text("256,7")
    audit("benchmark")
    shot("benchmark")
    pick("Mô hình").select_option(index=1)
    expect(export).to_have_count(0)
    expect(plot).to_be_visible()
    expect(rows()).to_have_count(5)
    expect(app.locator(".pg-takeaway")).to_contain_text("Chưa thấy mô hình nào")
    for key in ("verify","method"):
        nav.locator(f'label:has(input[value="{key}"])').click()
        switch = app.get_by_role("button",name="Chuyển sang Khoảng cá thể")
        expect(switch).to_be_visible()
        switch.click()
        expect(plot).to_be_visible()
        expect(pick("Chế độ")).to_have_value("Khoảng cá thể")
        pick("Chế độ").select_option(index=1)
    nav.locator('label:has(input[value="compare"])').click()
    select("Mô hình",4)
    expect(result).to_contain_text("M4 ·")
    for i in (0,1,2,3):
        select("Mô hình",i)
        if i==0:
            expect(result).to_contain_text("CI 95%")
            expect(app.locator(".pg-summary [role=status]")).to_contain_text("PI 95%")
    show(nav,"Dự đoán cá thể","Dự đoán theo")
    figures=app.get_by_role("group",name="Biểu đồ",exact=True)
    show(figures,"Thực tế và dự đoán","M3 · benchmark")
    expect(rows()).to_have_count(69)
    expect(app.locator(".pg-takeaway")).to_contain_text("RMSE 307,0")
    audit("actual")
    caption.locator("summary").first.click()
    shot("actual-predicted", app.locator(".pg-view"))
    select("Chế độ",0)
    expect(plot).to_have_attribute("alt",re.compile("M3 · conformal"))
    expect(app.locator(".pg-takeaway")).to_contain_text("258,2")
    show(figures,"Sai số theo loài","Sai số tuyệt đối")
    assert sum(map(int,rows().locator("td:nth-child(2)").all_inner_texts()))==69
    audit("species-errors")
    shot("prediction-errors", app.locator(".pg-view"))
    show(figures,"Phần dư","Histogram")
    assert sum(map(int,rows().locator("td:last-child").all_inner_texts()))==69
    shot("residual-histogram", app.locator(".pg-view"))
    app.get_by_role("button",name="Đặt lại").click()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    page.emulate_media(reduced_motion="reduce")
    assert app.locator(".pg-answer").evaluate("e=>getComputedStyle(e).animationName")=="none"
    for width,height in ((768,900),(390,844),(320,768)):
        viewport_check(width,height)
        assert pick("Mô hình").evaluate("""select => {
            const css = getComputedStyle(select), context = document.createElement('canvas').getContext('2d');
            context.font = css.font;
            const longest = Math.max(...Array.from(select.options, o => context.measureText(o.text).width));
            return longest <= select.clientWidth - parseFloat(css.paddingLeft) - parseFloat(css.paddingRight) - 14;
        }"""), width
        reset = app.get_by_role("button", name="Đặt lại")
        assert reset.evaluate("b=>b.scrollWidth<=b.clientWidth+1 && b.scrollHeight<=b.clientHeight+1"), width
    viewport_check(390,844)
    if touch:
        field.focus()
        atlas.locator('[data-measure="bill_length_mm"] .pg-target').tap()
        expect(app.locator('[data-field="bill_length_mm"] input[inputmode=decimal]')).to_be_focused()
        chip = stage.locator(".pg-halo")
        target = chip.evaluate("""e=>({x:e.parentElement.clientWidth*parseFloat(e.style.left)/100,
                                       y:e.parentElement.clientHeight*parseFloat(e.style.top)/100})""")
        inspector.select_option(index=2)
        stage.tap(position=target)
        expect(inspector.locator("option:checked")).to_contain_text("cá thể đang khảo sát")
    field.fill("196")
    expect(result).to_have_count(0)
    button.focus()
    expect(button).to_be_focused()
    button.press("Enter")
    expect(result.locator("h3")).to_be_focused()
    app.get_by_role("button",name="Đặt lại").click()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    app.get_by_role("button",name="Xem biểu đồ").click()
    expect(figures.get_by_role("radio",name="Xu hướng")).to_be_focused()
    page.keyboard.press("ArrowRight")
    expect(plot).to_have_attribute("alt",re.compile("Histogram"))
    expect(plot).to_have_attribute("data-layout","compact")
    audit("mobile")
    show(figures,"Xu hướng","Dự đoán theo")
    shot("prediction-narrow")
    viewport_check(1366,768)
    app.evaluate("e=>e.style.zoom='200%'")
    # Compact chart images and the specimen use ResizeObserver after the zoom reflow.
    page.wait_for_function("""e => e.scrollWidth <= e.clientWidth + 1""",
                           arg=app.element_handle(), timeout=5000)
    expect(button).to_be_visible()
    app.evaluate("e=>e.style.removeProperty('zoom')")
    page.emulate_media(forced_colors="active")
    field.fill("")
    expect(button).to_be_disabled()
    field.fill("197")
    expect(button).to_be_enabled()
    button.focus()
    expect(button).to_be_focused()
    page.keyboard.press("Enter")
    expect(result).to_contain_text("3.571,7 g")
    page.emulate_media(forced_colors="none")
    predict()
    if presentation:
        page.emulate_media(color_scheme="dark")
    else:
        page.evaluate("""async () => {
            await window.jupyterapp.commands.execute('apputils:change-theme', {theme:'JupyterLab Dark'});
        }""")
    audit("dark")
    show(nav, "So sánh mô hình", "Conformal 95%")
    app.get_by_role("button", name="Chỉnh số đo").click()
    expect(preset).to_be_focused()
    expect(result).to_contain_text("3.571,7 g")
    assert not page_errors, page_errors
    assert not external, external
    print("All application views, five models, two protocols, presets, reset and keyboard flows passed.")



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Local JupyterLab URL for a disposable copy of lab01.ipynb")
    parser.add_argument("--axe", type=Path, required=True, help="Local axe-core distribution (axe.min.js)")
    parser.add_argument("--presentation", action="store_true", help="Test the local Voilà launcher and block external HTTP")
    parser.add_argument("--touch", action="store_true", help="Exercise chart and anatomy through touch input")
    parser.add_argument("--browser", choices=("chromium", "firefox", "webkit"), default="chromium")
    parser.add_argument("--evidence-dir", type=Path, help="Optional folder for live screenshots")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = (playwright.chromium.launch(channel="chromium") if args.browser == "chromium"
                   else getattr(playwright, args.browser).launch())
        try:
            print(args.browser, browser.version)
            exercise(browser.new_page(viewport={"width": 1440, "height": 900}, has_touch=args.touch),
                     args.url, args.axe, args.evidence_dir, args.presentation, args.touch)
        finally:
            browser.close()
