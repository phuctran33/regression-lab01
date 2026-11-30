"""Check the public Voilà entrypoint with two isolated browser sessions."""
import argparse
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import expect, sync_playwright

if __package__:
    from .browser_recovery import record
else:
    from browser_recovery import record


CHANNEL = re.compile(r"/api/kernels/([0-9a-f-]{36})/channels")


def release(context, url, kernel):
    cookies = {cookie["name"]: cookie["value"] for cookie in context.cookies()}
    return context.request.post(urljoin(url, f"/voila/api/shutdown/{kernel}"),
                                headers={"X-XSRFToken": cookies["_xsrf"]})


def check(url, output):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", headless=True)
        contexts = [browser.new_context(viewport={"width": width, "height": height}, has_touch=width < 500)
                    for width, height in [(1366, 768), (390, 844)]]
        pages = [context.new_page() for context in contexts]
        channels = [[], []]
        failures = []
        for page, observed in zip(pages, channels, strict=True):
            page.on("websocket", lambda socket, observed=observed: observed.append(socket.url))
            page.on("pageerror", lambda error: failures.append(str(error)))
        starts = []
        for page in pages:
            starts.append(time.monotonic())
            response = page.goto(url, wait_until="commit", timeout=240_000)
            assert response.ok, response.status
        times = []
        for page, started in zip(pages, starts, strict=True):
            expect(page.locator(".pg-mass")).to_have_text("3.571,7 g", timeout=180_000)
            times.append(round(time.monotonic() - started, 2))
        kernels = [next(CHANNEL.search(address)[1] for address in addresses if CHANNEL.search(address))
                   for addresses in channels]
        assert len(set(kernels)) == 2
        if urlparse(url).scheme == "https":
            assert all(any(address.startswith("wss://") for address in addresses) for addresses in channels)
        a, b = pages
        a.get_by_role("button", name="Quan sát Gentoo").click()
        a.locator(".pg-predict").click()
        expect(a.locator(".pg-mass")).to_have_text("4.753,3 g")
        expect(b.locator(".pg-mass")).to_have_text("3.571,7 g")
        assert record(a)["species"] == "Gentoo" and record(b)["species"] == "Adelie"
        for i, context in enumerate(contexts):
            for j, kernel in enumerate(kernels):
                status = context.request.get(urljoin(url, f"/api/kernels/{kernel}")).status
                assert status == (200 if i == j else 404), (i, j, status)
        guest = browser.new_context()
        blocked = {}
        for path in ("/lab", "/tree", "/terminals/1", "/api/kernels", "/api/contents", "/source/present.py",
                     "/voila/files/Palmer%20Penguins.ipynb", f"/api/kernels/{kernels[0]}"):
            status = guest.request.get(urljoin(url, path)).status
            assert status == 404, (path, status)
            blocked[re.sub(r"[0-9a-f-]{36}$", "<other-kernel>", path)] = status
        assert guest.request.get(urljoin(url, "/healthz")).text().strip() == "ok"
        assert "Palmer Penguins" in guest.request.get(url).text()
        limited = guest.request.get(url, headers={"Accept": "text/html"})
        assert limited.status == 503 and limited.headers.get("retry-after"), limited.status
        guest.close()
        assert not failures, failures
        output.mkdir(parents=True, exist_ok=True)
        for name, page, context, kernel in zip(("desktop", "mobile"), pages, contexts, kernels, strict=True):
            page.screenshot(path=output / f"{name}.png")
            shutdown = release(context, url, kernel)
            assert shutdown.status == 204, shutdown.status
            context.close()
        browser.close()
        data = {"url": url, "chromium": browser.version, "two_independent_contexts": True,
                "seconds_to_first_results": times, "other_routes": blocked,
                "third_session": limited.status, "shutdown": 204}
        (output / "sessions.json").write_text(json.dumps(data, indent=2) + "\n")
        print(json.dumps(data, indent=2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    check(args.url, args.output)
