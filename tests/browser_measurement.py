"""Focused browser regressions shared by the notebook and the Voilà acceptance run."""
import csv
from io import StringIO
from urllib.parse import unquote

from playwright.sync_api import expect


def check_measurement_consistency(page, app):
    bill_key = "bill_length_mm"
    wing_key = "flipper_length_mm"

    def entry(key):
        return app.locator(f'[data-field="{key}"] input[inputmode]')

    def annotation(key):
        return app.locator(f'.pg-atlas [data-measure="{key}"] .pg-annotation')

    bill, wing = entry(bill_key), entry(wing_key)
    bill_slider = app.locator(f'[data-field="{bill_key}"] input[type=range]')
    wing_label = app.locator(f'[data-field="{wing_key}"] label')
    export = app.locator(".pg-export")
    reset = app.get_by_role("button", name="Đặt lại")
    bill.fill("44.6")
    expect(annotation(bill_key)).to_have_text("44,6 mm")
    wing_label.hover()
    for spelling in ("44.60", "44,6", "44.6", "45.2", "45x"):
        # Read synchronously in the input event's turn, before a kernel round trip is possible.
        snapshot = bill.evaluate("""(input, spelling) => {
            input.value = spelling;
            input.dispatchEvent(new Event("input", {bubbles:true}));
            const panel = input.closest(".penguin-panel");
            return {
                key:panel.dataset.measure, focused:document.activeElement === input,
                annotations:Object.fromEntries(Array.from(panel.querySelectorAll(".pg-atlas [data-measure]"),
                    mark => [mark.dataset.measure, mark.querySelector(".pg-annotation").textContent])),
                visibleSlider:panel.querySelector('[data-field="bill_length_mm"] [type=range]').getClientRects().length
            };
        }""", spelling)
        assert snapshot["key"] == bill_key and snapshot["focused"] and snapshot["visibleSlider"]
        assert snapshot["annotations"][wing_key] == "197 mm" and wing.input_value() == "197"
        expected = "Kiểm tra ô" if spelling == "45x" else "45,2 mm" if spelling == "45.2" else "44,6 mm"
        assert snapshot["annotations"][bill_key] == expected
    expect(bill).to_have_attribute("aria-invalid", "true")
    bill.fill("45,2")
    bill_slider.focus()
    wing_label.hover()
    expect(bill_slider).to_be_focused()
    bill_slider.press("ArrowRight")
    expect(bill).to_have_value("45,3")
    expect(annotation(bill_key)).to_have_text("45,3 mm")
    expect(annotation(wing_key)).to_have_text("197 mm")
    reset.click()
    expect(bill).to_have_value("44,5")
    expect(annotation(bill_key)).to_have_text("44,5 mm")
    expect(app.locator(".pg-atlas")).to_have_attribute("data-frame", "encounter")
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
    assert bill.evaluate("""input => {
        input.value = "46";
        input.dispatchEvent(new Event("input", {bubbles:true}));
        return !input.closest(".penguin-panel").querySelector(".pg-summary :is(.pg-mass,.pg-export)");
    }"""), "The previous result must retire in the same event as the changed measurement."
    reset.click()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")

    # The applied kernel snapshot still contains A when the second edit returns to A.
    # A native click must wait for that edit to be acknowledged on the measurement comm.
    bill.evaluate("""input => {
        for (const value of ["46", "44.5"]) {
            input.value = value;
            input.dispatchEvent(new Event("input", {bubbles:true}));
        }
        input.closest(".penguin-panel").querySelector(".pg-predict").click();
    }""")
    expect(export).to_be_visible()
    record, = csv.DictReader(StringIO(unquote(export.get_attribute("href").split(",", 1)[1]).lstrip("\ufeff")))
    assert float(record[bill_key]) == 44.5 and abs(float(record["prediction_g"]) - 3571.74242) < 1e-4

    # A select can also return to its previous label before the first edit reaches Python.
    for label in ("Mô hình", "Chế độ", "Mức bao phủ", "Giới tính", "Loài"):
        app.get_by_label(label, exact=True).evaluate("""select => {
            const previous = select.selectedIndex;
            for (const index of [previous === 0 ? 1 : 0, previous]) {
                select.selectedIndex = index;
                select.dispatchEvent(new Event("input", {bubbles:true}));
                select.dispatchEvent(new Event("change", {bubbles:true}));
            }
            select.closest(".penguin-panel").querySelector(".pg-predict").click();
        }""")
        expect(export).to_be_visible()
        record, = csv.DictReader(StringIO(unquote(export.get_attribute("href").split(",", 1)[1]).lstrip("\ufeff")))
        assert (record["model"], record["protocol"], record["nominal_coverage"],
                record["sex"], record["species"]) == ("OLS", "conformal", "0.95", "female", "Adelie")
        assert abs(float(record["prediction_g"]) - 3571.74242) < 1e-4

    # Pick a different specimen and model without waiting between native UI changes.
    app.evaluate("""panel => {
        const select = (node, index) => {
            node.selectedIndex = index;
            node.dispatchEvent(new Event("input", {bubbles:true}));
            node.dispatchEvent(new Event("change", {bubbles:true}));
        };
        const preset = panel.querySelector(".pg-preset select"), model = panel.querySelector(".pg-command select");
        select(preset, 2); select(preset, 3);
        select(model, 1); select(model, 2);
        panel.querySelector(".pg-predict").click();
    }""")
    expect(app.locator(".pg-point h3")).to_contain_text("M2")
    expect(app.locator(".pg-point")).to_contain_text("Gentoo")
    record, = csv.DictReader(StringIO(unquote(export.get_attribute("href").split(",", 1)[1]).lstrip("\ufeff")))
    assert record["model"] == "M2" and record["species"] == "Gentoo"
    for key in ("flipper_length_mm", "bill_length_mm", "bill_depth_mm"):
        value = float(entry(key).input_value().replace(",", "."))
        assert float(record[key]) == value
        expect(annotation(key)).to_have_text(entry(key).input_value() + " mm")
    preset = app.locator(".pg-preset select")
    preset.select_option(index=preset.evaluate("select => select.selectedIndex"))
    expect(export).to_be_visible()
    app.locator(".pg-predict").click()
    expect(app.locator(".pg-point")).to_contain_text("Gentoo")
    reset.click()
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g")
