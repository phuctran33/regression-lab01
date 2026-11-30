"""Headless kernel-channel fault injection for the notebook and Voilà."""
import argparse
import csv
from io import StringIO
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlparse

from playwright.sync_api import expect, sync_playwright

if __package__:
    from .browser_prediction import capture_viewport
else:
    from browser_prediction import capture_viewport


class KernelChannel:
    def __init__(self, page):
        self.routes = []
        self.hold = None
        self.held = []
        self.cut = False
        self.missed = 0
        self.kernel_id = None
        page.route_web_socket(re.compile(r"/kernels/[^/?]+/channels"), self.connect)

    def connect(self, route):
        kernel_id = urlparse(route.url).path.split("/")[-2]
        if self.kernel_id and self.kernel_id != kernel_id:
            route.connect_to_server()
            return
        if self.cut:
            route.close()
            return
        server = route.connect_to_server()
        self.routes.append((route, server, kernel_id))

        def send(frame):
            if self.hold == "write" and kernel_id == self.kernel_id:
                self.held.append(frame)
            else:
                server.send(frame)

        def receive(frame):
            if self.hold == "read" and kernel_id == self.kernel_id:
                self.held.append(frame)
            else:
                route.send(frame)

        route.on_message(send)
        server.on_message(receive)

    def disconnect(self):
        self.cut = True
        for route, server, kernel_id in self.routes:
            if kernel_id != self.kernel_id:
                continue
            route.close()
            server.close()
        self.missed += len(self.held)
        self.held.clear()
        self.hold = None

    def deliver(self, frames):
        route = next(r for r, _, kernel_id in reversed(self.routes) if kernel_id == self.kernel_id)
        for frame in frames:
            route.send(frame)


def decoded(frame):
    return frame.decode(errors="ignore") if isinstance(frame, bytes) else frame


def idle(frame):
    return bool(re.search(r'"execution_state"\s*:\s*"idle"', decoded(frame)))


def open_app(page, url):
    page.goto(url, wait_until="commit", timeout=180_000)
    if "/tree/" in url:
        path = unquote(urlparse(url).path.split("/tree/", 1)[1])
        page.wait_for_function("() => !!window.jupyterapp", timeout=120_000)
        page.evaluate("""async path => {
          const app = window.jupyterapp;
          await app.restored;
          const w = await app.commands.execute('docmanager:open', {path});
          await w.context.ready;
          await w.sessionContext.ready;
          await w.sessionContext.session.kernel.info;
          app.shell.collapseLeft();
          await app.commands.execute('notebook:run-all-cells');
          const index = w.content.widgets.findIndex(c => c.model.sharedModel.getSource().includes('display(prediction_app.panel)'));
          await w.content.scrollToItem(index);
        }""", path)
    app = page.locator(".penguin-panel")
    expect(app.locator(".pg-mass")).to_have_text("3.571,7 g", timeout=180_000)
    return app


def record(app):
    href = app.locator(".pg-export").get_attribute("href")
    return next(csv.DictReader(StringIO(unquote(href.split(",", 1)[1]).lstrip("\ufeff"))))


def exercise(page, url, evidence, baseline=False):
    channel = KernelChannel(page)
    app = open_app(page, url)
    channel.kernel_id = (page.evaluate(
        "() => window.jupyterapp?.shell.currentWidget?.sessionContext?.session?.kernel?.id"
    ) or channel.routes[-1][2])
    bill = app.locator("[data-field=bill_length_mm] input[inputmode]")
    button = app.locator(".pg-predict")
    notice = app.locator(".pg-summary .pg-notice")
    retry = app.get_by_role("button", name="Tính lại kết quả")
    link = app.locator(".pg-export")

    def snapshot(name):
        if evidence:
            return capture_viewport(page, app, evidence / (name + ".png"), app.locator(".pg-summary"))

    def disconnect(name):
        channel.disconnect()
        expect(notice).to_contain_text("Mất kết nối", timeout=30_000)
        expect(link).to_have_count(0)
        if not baseline:
            expect(app.locator(".pg-chart")).not_to_be_visible()
        snapshot(name + "-lost")
        channel.cut = False
        expect(retry).to_be_visible(timeout=45_000)
        expect(link).to_have_count(0)
        if not baseline:
            expect(app.locator(".pg-chart")).not_to_be_visible()
        snapshot(name + "-recovered")

    channel.hold = "read"
    bill.fill("45.2")
    expect(link).to_have_count(0)
    page.wait_for_timeout(1000)
    # Inspect actual frames from the server, without delivering them to the browser.
    # "applied_inputs" is sent only after the Python observers accept a measurement.
    late_replies = [frame for frame in channel.held if idle(frame)]
    assert late_replies, "Keep the old acknowledgment to deliver after a new edit."
    assert any("applied_inputs" in decoded(f) and "45.2" in decoded(f) for f in channel.held), (
        "The kernel must accept the edit before disconnect.")
    withheld = len(channel.held)
    disconnect("accepted")
    retry.click()
    if baseline:
        page.wait_for_timeout(1200)
        stalled = link.count() == 0
        snapshot("accepted-recalc")
        app.locator(".pg-reset").click()
        page.wait_for_timeout(1200)
        reset_stalled = link.count() == 0
        snapshot("accepted-reset")
        print(json.dumps({"recalculation_stalled": stalled, "reset_stalled": reset_stalled,
                          "kernel_frames_withheld": withheld}), flush=True)
        assert stalled, "This fault should reproduce the missing-acknowledgment problem on db3f7de."
        return
    expect(link).to_be_visible(timeout=25_000)
    expect(app.locator(".pg-chart")).to_be_visible()
    accepted = record(app)
    assert float(accepted["bill_length_mm"]) == 45.2
    expect(bill).to_have_value("45,2")
    expect(app.locator(".pg-atlas [data-measure=bill_length_mm] .pg-annotation")).to_have_text("45,2 mm")
    snapshot("accepted-recalc")

    channel.hold = "read"
    bill.fill("45.3")
    button.click()
    page.wait_for_timeout(500)
    new_replies = [frame for frame in channel.held if idle(frame)]
    assert new_replies
    channel.deliver(frame for frame in channel.held if not idle(frame))
    channel.held.clear()
    channel.deliver(late_replies)
    page.wait_for_timeout(400)
    assert not any("pg-export" in decoded(frame) for frame in channel.held), "Old idle released a new prediction."
    expect(link).to_have_count(0)
    channel.hold = None
    channel.deliver(new_replies)
    expect(link).to_be_visible(timeout=25_000)
    assert float(record(app)["bill_length_mm"]) == 45.3

    channel.hold = "write"
    bill.fill("44.7")
    expect(link).to_have_count(0)
    page.wait_for_timeout(300)
    assert any("44.7" in decoded(f) for f in channel.held), "The browser edit must be held before forwarding to Python."
    disconnect("not-sent")
    expect(bill).to_have_value("45,3")
    app.locator(".pg-reset").click()
    expect(link).to_be_visible(timeout=25_000)
    assert float(record(app)["bill_length_mm"]) == 44.5
    bill.fill("44.7")
    button.click()
    expect(link).to_be_visible(timeout=25_000)
    assert float(record(app)["bill_length_mm"]) == 44.7

    channel.hold = "read"
    model = app.get_by_label("Mô hình", exact=True)
    model.select_option(index=2)
    page.wait_for_timeout(1000)
    assert any("applied_inputs" in decoded(f) and "M2" in decoded(f) for f in channel.held)
    disconnect("dropdown")
    retry.click()
    expect(link).to_be_visible(timeout=25_000)
    assert record(app)["model"] == "M2"
    model.select_option(index=0)
    model.select_option(index=2)
    button.click()
    expect(link).to_be_visible(timeout=25_000)
    assert record(app)["model"] == "M2"
    snapshot("dropdown-recalc")

    app.get_by_label("Chế độ", exact=True).select_option(label="Benchmark")
    app.locator(".pg-nav label").filter(has_text="Kiểm chứng khoảng").click()
    switch = app.locator(".pg-switch")
    expect(switch).to_be_visible()
    channel.hold = "read"
    switch.press("Space")
    expect(app.locator(".pg-chapter h3")).to_be_focused()
    page.wait_for_timeout(500)
    assert channel.held
    channel.hold = None
    channel.deliver(channel.held)
    channel.held.clear()
    expect(switch).not_to_be_visible()
    expect(app.locator(".pg-chapter h3")).to_be_focused()
    print(json.dumps({"accepted_edit": accepted["bill_length_mm"], "reset_and_new_edit": "44.7",
                      "dropdown_and_aba": "M2", "late_idle_did_not_release_new_edit": True,
                      "delayed_benchmark_to_conformal_kept_focus": True,
                      "frames_withheld": channel.missed}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768}, reduced_motion="reduce")
        print("Chromium", browser.version, flush=True)
        exercise(page, args.url, args.evidence, args.baseline)
