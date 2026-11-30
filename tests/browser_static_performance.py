"""Measure opening and prediction in Chromium with fresh contexts on either Lab01 host."""
import argparse
import json
import time
from datetime import datetime
from pathlib import Path

from playwright.sync_api import TimeoutError, sync_playwright

from browser_deployment import CHANNEL, release
from browser_recovery import record

PROBE = r"""
(() => {
  const visible = node => node && node.getClientRects().length &&
    !node.closest('[hidden]') && getComputedStyle(node).visibility !== 'hidden';
  const probe = window.palmerTiming = { opening: {}, vitals: {}, items: [] };
  for (const [type, observe] of [
    ['largest-contentful-paint', e => probe.vitals.lcp = e.startTime],
    ['layout-shift', e => { if (!e.hadRecentInput) probe.vitals.cls = (probe.vitals.cls || 0) + e.value; }],
    ['event', e => { if (e.interactionId) probe.vitals.longestObservedInteraction =
      Math.max(probe.vitals.longestObservedInteraction || 0, e.duration); }],
  ]) {
    try { new PerformanceObserver(list => list.getEntries().forEach(observe))
      .observe({type, buffered: true, ...(type === 'event' && {durationThreshold: 16})}); } catch {}
  }
  const sample = () => {
    const chart = document.querySelector('.pg-chart [data-chart-ready], .pg-chart img');
    const elapsed = performance.now();
    if (visible(document.querySelector('.pg-predict'))) probe.opening.form ??= elapsed;
    const csv = document.querySelector('.pg-answer .pg-export');
    if (visible(csv)) {
      probe.opening.result ??= elapsed;
      if (probe.pending?.start != null && csv.href !== probe.pending.previousCSV) {
        probe.pending.result ??= elapsed - probe.pending.start;
      }
    }
    if (visible(chart) && (chart.tagName !== 'IMG' || chart.complete && chart.naturalWidth)) {
      probe.opening.chart ??= elapsed;
      if (probe.pending?.result != null && (chart.tagName === 'svg' ?
        chart !== probe.previousPlot : chart.src !== probe.pending.previousChart)) {
        probe.pending.chart ??= elapsed - probe.pending.start;
      }
    }
  };
  new MutationObserver(sample).observe(document, {childList: true, subtree: true, attributes: true});
  window.addEventListener('load', sample, true);
  document.addEventListener('click', event => {
    if (event.target.closest('.pg-predict') && probe.pending) probe.pending.start ??= performance.now();
  }, true);
})();
"""

INTERACTION = """value => {
  const probe = window.palmerTiming;
  const chart = document.querySelector('.pg-chart [data-chart-ready], .pg-chart img');
  probe.previousPlot = chart;
  probe.pending = {value, previousChart: chart?.src,
    previousCSV: document.querySelector('.pg-answer .pg-export')?.href};
  probe.items.push(probe.pending);
}"""


def run(browser, url, mode, openings, interactions):
    successes = 0
    mobile = mode == "mobile"
    for attempt in range(openings + 3):
        if successes == openings:
            return
        trial = successes
        context = browser.new_context(
            viewport={"width": 390, "height": 844} if mobile else {"width": 1366, "height": 768},
            has_touch=mobile, is_mobile=mobile, device_scale_factor=2 if mobile else 1,
        )
        page = context.new_page()
        if mobile:
            cdp = context.new_cdp_session(page)
            cdp.send("Network.enable")
            cdp.send("Network.emulateNetworkConditions", {
                "offline": False, "latency": 150, "downloadThroughput": 200_000,
                "uploadThroughput": 93_750,
            })
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        kernels = set()
        page.on("websocket", lambda socket: kernels.add(match[1]) if (match := CHANNEL.search(socket.url)) else None)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.add_init_script(PROBE)
        try:
            started = datetime.now().astimezone().isoformat()
            response = page.goto(url, wait_until="commit", timeout=180_000)
            if not response.ok:
                yield {"trial": trial + 1, "attempt": attempt + 1, "profile": mode, "started": started,
                       "httpStatus": response.status, "retryAfter": response.headers.get("retry-after"),
                       "elapsedMs": page.evaluate("performance.now()")}
                if response.status != 503:
                    raise RuntimeError(f"Navigation returned HTTP {response.status}")
                time.sleep(max(30, int(response.headers.get("retry-after", "30"))))
                continue
            page.wait_for_function("palmerTiming.opening.chart && palmerTiming.opening.result", timeout=180_000)
            opening = page.evaluate("""() => {
              const nav = performance.getEntriesByType('navigation')[0];
              const resources = performance.getEntriesByType('resource');
              return { ...palmerTiming.opening, ttfb: nav.responseStart, serverWait: nav.responseStart - nav.requestStart,
                navigationBytes: nav.transferSize, transferredBytesBeforeChart: nav.transferSize +
                  resources.reduce((sum, entry) => sum + entry.transferSize, 0) };
            }""")
            assert record(page)["model"] == "OLS"
            for value in range(196 + trial * interactions, 196 + (trial + 1) * interactions):
                wing = 196 + (value - 196) % 22
                page.evaluate(INTERACTION, wing)
                page.locator("[data-field=flipper_length_mm] input[inputmode]").fill(str(wing))
                page.locator(".pg-answer .pg-export").wait_for(state="hidden", timeout=10_000)
                page.locator(".pg-predict").click()
                try:
                    page.wait_for_function("palmerTiming.pending.chart != null", timeout=18_000)
                    assert float(record(page)["flipper_length_mm"]) == wing
                except TimeoutError:
                    page.evaluate("palmerTiming.pending.timeout = true")
            result = page.evaluate("({vitals: palmerTiming.vitals, interactions: palmerTiming.items.map(({previousChart, previousCSV, ...timing}) => timing)})")
            successes += 1
            yield {"trial": trial + 1, "attempt": attempt + 1, "profile": mode, "started": started, **opening, **result, "pageErrors": errors}
        finally:
            for kernel in kernels:
                res = release(context, url, kernel)
                if res.status != 204:
                    print(f"Session cleanup returned HTTP {res.status}", flush=True)
            context.close()
            time.sleep(1)
    if successes < openings:
        raise RuntimeError(f"Completed only {successes}/{openings} {mode} openings")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("output", type=Path)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--openings", type=int, default=5)
    parser.add_argument("--interactions", type=int, default=6)
    args = parser.parse_args()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium", headless=True)
        report = {"url": args.url, "sha": args.sha, "chromium": browser.version, "units": "ms / bytes",
                  "cache": "new context per navigation", "samples": []}
        for profile in ("desktop", "mobile"):
            for sample in run(browser, args.url, profile, args.openings, args.interactions):
                report["samples"].append(sample)
                args.output.write_text(json.dumps(report, indent=2) + "\n")
                print(profile, sample["trial"], (round(sample["result"]), round(sample["chart"]))
                      if "result" in sample else f'HTTP {sample["httpStatus"]}', flush=True)


if __name__ == "__main__":
    main()
