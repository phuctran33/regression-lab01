"""Exercise session replacement in a local cloud-mode Voilà process with a fitted cache."""
import argparse
import json
import time
from pathlib import Path
from urllib.parse import urljoin

from playwright.sync_api import TimeoutError, expect, sync_playwright

from browser_deployment import CHANNEL, release
from browser_recovery import record

STORAGE = "palmer-voila-form"


def check(url, wait_for_cull):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium")
        context = browser.new_context(viewport={"width": 1366, "height": 768})
        page = context.new_page()
        kernel_ids = []
        page.on("websocket", lambda ws: kernel_ids.append(match[1]) if (match := CHANNEL.search(ws.url)) else None)
        page_errors = []
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        export = page.locator(".pg-export")
        measure = page.locator("[data-field=bill_length_mm] input[inputmode]")
        button = page.locator(".pg-predict")

        def wait_result(model="OLS", measurement=None):
            expect(export).to_be_visible(timeout=25_000)
            row = record(page)
            assert row["model"] == model, row
            if measurement is not None:
                assert float(row["bill_length_mm"]) == measurement, row
            return row

        page.goto(url)
        wait_result()
        assert context.request.get(urljoin(url, "/healthz")).headers["x-palmer-cache-sha256"]
        assert context.request.get(urljoin(url, f"/api/kernels/{kernel_ids[-1]}"),
                                   headers={"Cookie": "palmer_session=invalid"}).status == 404

        # Dispatch the measurement, model selection and prediction without waiting for a comm reply.
        page.evaluate("""() => {
          const input = document.querySelector('[data-field=bill_length_mm] input[inputmode]');
          const model = document.querySelector('.pg-command select');
          input.value = '44,7';
          input.dispatchEvent(new Event('input', {bubbles:true}));
          model.selectedIndex = 2;
          for (const type of ['input','change']) model.dispatchEvent(new Event(type, {bubbles:true}));
          document.querySelector('.pg-predict').click();
        }""")
        first_click = True
        try:
            export.wait_for(timeout=14_000)
            wait_result("M2", 44.7)
        except (AssertionError, TimeoutError):
            first_click = False
            button.click()
            wait_result("M2", 44.7)

        page.wait_for_function("(key) => JSON.parse(sessionStorage.getItem(key))?.inputs?.bill_length_mm === 44.7",
                               arg=STORAGE)
        original = kernel_ids[-1]
        page.reload()
        expect(measure).to_have_value("44,7")
        wait_result("M2", 44.7)
        assert kernel_ids[-1] != original

        page.evaluate("""key => {
          const saved = JSON.parse(sessionStorage.getItem(key));
          saved.version = 'incompatible';
          sessionStorage.setItem(key, JSON.stringify(saved));
        }""", STORAGE)
        page.reload()
        wait_result()
        assert float(record(page)["bill_length_mm"]) == 44.5

        tab = context.new_page()
        tab_kernels = []
        tab.on("websocket", lambda ws: tab_kernels.append(match[1]) if (match := CHANNEL.search(ws.url)) else None)
        tab.goto(url)
        expect(tab.locator(".pg-mass")).to_have_text("3.571,7 g", timeout=25_000)
        tab.close()

        if wait_for_cull:
            measure.fill("45.2")
            button.click()
            wait_result("OLS", 45.2)
            page.wait_for_function("(key) => JSON.parse(sessionStorage.getItem(key))?.inputs?.bill_length_mm === 45.2",
                                   arg=STORAGE)
            culled = kernel_ids[-1]
            start = time.monotonic()
            while time.monotonic() - start < wait_for_cull:
                time.sleep(min(30, wait_for_cull - (time.monotonic() - start)))
            for ended in (culled, tab_kernels[-1]):
                assert context.request.get(urljoin(url, f"/api/kernels/{ended}")).status == 404
            page.reload()
            expect(measure).to_have_value("45,2")
            wait_result("OLS", 45.2)

        if not wait_for_cull:
            cleanup = release(context, url, tab_kernels[-1]).status
            assert cleanup in (204, 404)
        assert release(context, url, kernel_ids[-1]).status == 204
        context.close()
        result = {"url": url, "rapidEditFirstClick": first_click, "wrongCookie404": True,
                  "reloadRestored": True, "tabIndependent": True, "incompatibleVersionRejected": True,
                  "cullAfterIdleSeconds": wait_for_cull, "cullRecovery": bool(wait_for_cull),
                  "pageErrors": page_errors}
        print(json.dumps(result, indent=2), flush=True)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    parser.add_argument("--wait-for-cull", type=int, default=0)
    args = parser.parse_args()
    proof = check(args.url, args.wait_for_cull)
    args.output.write_text(json.dumps(proof, indent=2) + "\n")
