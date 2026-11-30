"""Verify that a live prediction arrives before its chart and that edits retire both."""
import argparse
import json
import re
from statistics import median
from time import perf_counter

from playwright.sync_api import expect, sync_playwright

if __package__:
    from .browser_deployment import CHANNEL, release
    from .browser_recovery import decoded, record
else:
    from browser_deployment import CHANNEL, release
    from browser_recovery import decoded, record


def check(page, url):
    output = page.locator(".pg-answer")
    export = output.locator(".pg-export")
    plot = page.locator(".pg-chart img")
    wing = page.locator("[data-field=flipper_length_mm] input[inputmode]")
    button = page.locator(".pg-predict")
    waiting = []
    hold_chart = False
    hold_edit = False
    unsent = []
    channels = set()

    def proxy(browser):
        channels.add(CHANNEL.search(browser.url)[1])
        server = browser.connect_to_server()

        def receive(frame):
            if hold_chart and re.search(r'"prediction_revision"\s*:\s*[1-9]', decoded(frame)):
                waiting.append((browser, frame))
            else:
                browser.send(frame)

        def send(frame):
            if hold_edit:
                unsent.append((server, frame))
            else:
                server.send(frame)

        server.on_message(receive)
        browser.on_message(send)

    page.route_web_socket(CHANNEL, proxy)
    started = perf_counter()
    response = page.goto(url, wait_until="commit", timeout=180_000)
    assert response.ok, response.status
    try:
        expect(output.locator(".pg-mass")).to_have_text("3.571,7 g", timeout=150_000)
        expect(plot).to_be_visible(timeout=30_000)
        opening = perf_counter() - started
        time_to_result, time_to_chart = [], []
        for value in (196, 198, 199, 200, 201):
            wing.fill(str(value))
            expect(export).to_have_count(0)
            started = perf_counter()
            button.click()
            expect(export).to_be_visible(timeout=25_000)
            time_to_result.append(round(perf_counter() - started, 3))
            assert float(record(page)["flipper_length_mm"]) == value
            expect(plot).to_be_visible(timeout=25_000)
            time_to_chart.append(round(perf_counter() - started, 3))

        hold_chart = True
        wing.fill("202")
        button.click()
        expect(export).to_be_visible(timeout=25_000)
        assert float(record(page)["flipper_length_mm"]) == 202
        expect(plot).not_to_be_visible()
        chart_caption = page.locator(".pg-takeaway")
        expect(chart_caption).to_contain_text("Dấu sao", timeout=25_000)
        held_caption = chart_caption.inner_text()
        deadline = perf_counter() + 10
        while not waiting and perf_counter() < deadline:
            page.wait_for_timeout(50)
        assert waiting, "Held an actual chart comm packet"

        hold_edit = True
        wing.fill("203")
        expect(export).to_have_count(0)
        hold_chart = False
        for browser, frame in waiting:
            browser.send(frame)
        expect(plot).to_have_attribute("alt", held_caption)
        expect(plot).not_to_be_visible()
        expect(export).to_have_count(0)
        hold_edit = False
        for server, frame in unsent:
            server.send(frame)
        button.click()
        expect(export).to_be_visible(timeout=25_000)
        assert float(record(page)["flipper_length_mm"]) == 203
        expect(plot).to_be_visible(timeout=25_000)

        page.set_viewport_size({"width": 390, "height": 844})
        for value in (204, 205, 206):
            wing.fill(str(value))
            expect(export).to_have_count(0)
            button.press("Enter")
            expect(output.locator("h3")).to_be_focused(timeout=25_000)
            expect(plot).to_be_visible(timeout=25_000)
            expect(output.locator("h3")).to_be_focused()
            assert float(record(page)["flipper_length_mm"]) == value
        print(json.dumps({"opening_seconds": round(opening, 2), "result_seconds": time_to_result,
                          "chart_seconds": time_to_chart, "result_median": median(time_to_result),
                          "chart_median": median(time_to_chart), "late_chart_ignored": True,
                          "mobile_keyboard_focus_retained": True}), flush=True)
    finally:
        for kernel in channels:
            release(page.context, url, kernel)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", headless=True)
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        check(page, args.url)
        browser.close()
