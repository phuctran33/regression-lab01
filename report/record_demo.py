"""Record the report example and the verification views in Chromium."""

import argparse
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from time import monotonic

from playwright.sync_api import expect, sync_playwright

HERE = Path(__file__).resolve().parent
VIEWPORT = {"width": 1440, "height": 810}


def timestamp(seconds):
    minutes, millis = divmod(round(seconds * 1000), 60000)
    seconds, millis = divmod(millis, 1000)
    return f"00:{minutes:02d}:{seconds:02d},{millis:03d}"


def record(url, output, screenshot):
    captions = []
    with TemporaryDirectory(prefix="palmer-demo-") as scratch:
        work = Path(scratch)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chromium")
            context = browser.new_context(viewport=VIEWPORT, record_video_dir=work,
                                          record_video_size=VIEWPORT, accept_downloads=True,
                                          reduced_motion="reduce")
            page = context.new_page()
            start = monotonic()

            def keep(text, seconds):
                begin = monotonic() - start
                page.wait_for_timeout(seconds * 1000)
                captions.append((begin, monotonic() - start, text))

            def select_model(value):
                page.locator("#pg-model").select_option(value)

            def fill(field, value):
                page.locator(f"[data-field={field}] input[type=text]").fill(value)

            def section(value):
                page.locator(f".pg-nav label:has(input[value={value}])").click()

            def assert_chart():
                expect(page.locator(".pg-plot-stage svg[data-chart-ready]")).to_be_visible()

            page.goto(url)
            answer = page.locator(".pg-answer")
            predict = page.get_by_role("button", name="Dự đoán", exact=True)
            expect(answer).to_be_visible(timeout=20000)
            keep("LAB 01  /  PALMER PENGUINS\nDự đoán khối lượng cơ thể bằng năm mô hình hồi quy", 4)
            for field, value in (("flipper_length_mm", "190"), ("bill_length_mm", "38,5"),
                                 ("bill_depth_mm", "17,9")):
                fill(field, value)
                page.wait_for_timeout(400)
            predict.click()
            expect(answer).to_contain_text("3.455,1 g")
            expect(answer).to_contain_text("2.818,8–4.091,3 g")
            page.evaluate("document.activeElement.blur(); window.scrollTo(0, 0)")
            if screenshot:
                page.evaluate("document.fonts.ready")
                bounds = page.locator(".pg-field").bounding_box()
                page.screenshot(path=screenshot, clip={"x": 0, "y": 0, "width": VIEWPORT["width"],
                                                       "height": int(bounds["y"] + bounds["height"])})
            keep("OLS cho Adelie cái: cánh bơi 190 mm, mỏ dài 38,5 mm và sâu 17,9 mm.\n"
                 "Dự đoán 3.455,1 g. Khoảng cá thể mục tiêu 95%: 2.818,8–4.091,3 g.", 7)

            fill("flipper_length_mm", "200")
            predict.click()
            expect(answer).to_contain_text("3.580,5 g")
            keep("Tăng riêng cánh bơi lên 200 mm.\nDự đoán OLS tăng lên 3.580,5 g khi bốn đầu vào còn lại giữ nguyên.", 5)
            select_model("M2")
            predict.click()
            expect(answer).to_contain_text("3.577,4 g")
            keep("Cùng bộ số đo, M2 dự đoán 3.577,4 g.\nĐổi mô hình sẽ đổi cả dự đoán điểm lẫn khoảng cá thể.", 5)

            assert_chart()
            page.locator(".pg-view").scroll_into_view_if_needed()
            keep("Biểu đồ xu hướng thay một biến và giữ cố định các đầu vào còn lại.", 4)
            section("verify")
            page.locator("#pg-level").select_option("0.9")
            assert_chart()
            expect(page.locator(".pg-takeaway")).to_contain_text("62/69")
            keep("Kiểm chứng M2 ở mức 90%: 62/69 cá thể test nằm trong khoảng.", 5)
            page.locator("#pg-level").select_option("0.95")
            assert_chart()
            expect(page.locator(".pg-takeaway")).to_contain_text("68/69")
            keep("Tăng mức mục tiêu lên 95%: 68/69 cá thể nằm trong khoảng.\n"
                 "Các tỷ lệ này mô tả tập kiểm tra đã dùng trong nghiên cứu.", 5)

            section("compare")
            page.locator("#pg-protocol").select_option("full")
            assert_chart()
            table = page.get_by_text("MAE (g) khi chỉ huấn luyện từ các năm trước", exact=True)
            table.click()
            header = page.get_by_text("2009 · n=119", exact=True)
            expect(header).to_be_visible()
            header.evaluate("node => node.closest('table').scrollIntoView({block:'center'})")
            keep("Benchmark đối chiếu năm mô hình trên cùng 69 cá thể.\n"
                 "Bảng theo năm dự đoán 2008 và 2009 bằng dữ liệu của các năm trước.", 6)

            section("predict")
            page.locator("#pg-protocol").select_option("conformal")
            predict.click()
            expect(answer).to_contain_text("3.577,4 g")
            with page.expect_download() as download:
                page.get_by_role("link", name="Tải CSV").click()
            assert download.value.suggested_filename == "palmer-M2.csv"
            keep("Tải CSV để lưu đầu vào, mô hình, dự đoán và thống kê.\n"
                 "Số liệu, mã nguồn và PDF được bàn giao trong repository Lab 01.", 5)
            video = page.video
            context.close()
            recording = video.path()
            browser.close()

        subtitles = "\n\n".join(
            f"{index}\n{timestamp(begin)} --> {timestamp(end)}\n{text}"
            for index, (begin, end, text) in enumerate(captions, 1)
        )
        (work / "demo.srt").write_text(subtitles + "\n", encoding="utf-8")
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(recording),
             "-vf", "pad=1440:940:0:0:color=0x142631,subtitles=demo.srt:"
                    "force_style='FontName=Arial,FontSize=11,Outline=0,MarginV=9,Alignment=2'",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart",
             str(output)], cwd=work, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--output", type=Path, default=HERE / "demo.mp4")
    parser.add_argument("--screenshot", type=Path)
    args = parser.parse_args()
    record(args.url, args.output.resolve(), args.screenshot)
