# Biên bản nghiệm thu Lab 01

Đối chiếu đề *Machine Learning – Lab 01: Linear Regression Project*, ba trang. Mục 3.1–3.4 quy định nội dung thực hiện. Mục 4 khuyến nghị PDF 10–20 trang và quy định gói nộp. Đề không ấn định trọng số điểm. Bảng điểm dưới đây dùng thang audit nội bộ cho phạm vi kỹ thuật. Hồ sơ hành chính được để lại theo yêu cầu của nhóm.

## Ma trận đối chiếu

| Yêu cầu | Bằng chứng đã kiểm | Trang PDF | Điểm nội bộ |
| --- | --- | --- | ---: |
| 3.1 · Bài toán và mục tiêu | Đích liên tục theo gam, năm đầu vào, phạm vi dữ liệu và câu hỏi nghiên cứu | 3–4 | 15/15 |
| 3.2 · Xây dựng mô hình | OLS và M1–M4, biện minh cho biến, tiền xử lý, dạng hàm, lưới tham số và kiểm tra hội tụ | 4–10 | 25/25 |
| 3.3 · Đánh giá và diễn giải | Bốn chỉ số, cùng ID test, bootstrap, nested CV có chọn biến, dự đoán năm sau, suy luận và khoảng | 10–17, 19 | 35/35 |
| 3.4 · Ứng dụng | Nhập và đổi giá trị, đầu ra, xu hướng, kiểm chứng khoảng, CSV và nối đúng predictor của cả hai chế độ | 18 | 15/15 |
| 4 · Báo cáo và bằng chứng demo | PDF từ nguồn Markdown, mục lục, hình, bảng, nguồn tham khảo và video cùng kịch bản | 1–20 | 10/10 |
| **Tổng kỹ thuật** | **Đạt các tiêu chí trong phạm vi đã đối chiếu. Điểm chính thức do giảng viên quyết định.** | | **100/100** |

## Kiểm tra số liệu và phiên bản

- Bản đối chiếu trước khi sửa là `e54d5e4`, kế thừa `3151f4a`. `main` tại `53442f8` có PDF nháp sáu trang ngày 30/11. Bản PDF nộp được dựng lại trên `audit/lab01-final`. Phân công được kiểm từ issue nhóm và PR đã tích hợp. [Lịch sử nhánh audit](https://github.com/phuctran33/regression-lab01/commits/audit/lab01-final) · [Phân công và nghiệm thu](https://github.com/phuctran33/regression-lab01/pull/17)
- Benchmark giữ 273 mẫu huấn luyện và thứ tự 69 ID test. Chạy lại cho cùng dự đoán theo ID, bốn chỉ số, bootstrap, cấu hình và các cận khoảng đã công bố. Số liệu suy luận OLS được đối chiếu từ ma trận thiết kế, bao gồm SE, HC3, CI và PI. Ở hai lần fit M3 chính, ngưỡng $10^{-8}$ g cho mức đổi dự đoán tối đa 0,0376 và 0,0354 g. [Số liệu có thể tái lập](comparison.json)
- CV lồng nhau chọn bộ biến bên trong từng fold ngoài. Conformal dự đoán và chọn biến từ 218 mẫu, dùng 55 mẫu chỉ để hiệu chỉnh. Bảy ứng viên gồm các tập con của bộ đầu vào ứng dụng. Bộ chọn giữ đủ năm biến ở cả năm fold ngoài và trong lượt hiệu chỉnh chính. Kiểm thử thay đổi nhãn hiệu chỉnh xác nhận bộ biến và dự đoán điểm giữ nguyên, trong khi bán kính đổi. [Mã chọn biến](../source/training.py) · [Kiểm thử](../tests/test_conformal.py)
- Kiểm tra theo năm dùng 109 mẫu năm 2007 để chấm 114 mẫu năm 2008, sau đó dùng 223 mẫu năm 2007–2008 để chấm 119 mẫu năm 2009. Vòng chọn và hiệu chỉnh chỉ thấy dữ liệu năm trước. Khoảng OLS mức 95% bao phủ lần lượt 107/114 và 111/119. Phép thử phản ánh chuyển dịch trong bộ Palmer. Dữ liệu mới ngoài nghiên cứu và đánh giá triển vọng vẫn chưa có. [Mã đánh giá và ID các tập](../source/analysis/comparison.py)
- Notebook chạy từ kernel sạch. 53 unit test và năm CLI qua kiểm tra tích hợp. Bộ đối chiếu Node và Chromium kiểm 4.480 đầu vào, gồm 175.410 phép so sánh dự đoán, cận, bán kính và thứ tự ID. Sai khác tối đa $3{,}64\times10^{-12}$ g. Mục So sánh trên Web và Voilà đọc kết quả theo năm từ `comparison.json`. [Bộ kiểm Chromium](../tests/browser_static.py)
- PDF dùng 20 trang A4 với mục lục liên kết, công thức, 19 bảng và 7 hình. SHA-256 của Markdown và số liệu nằm trong metadata PDF. SHA-256 của cùng `comparison.json` nằm trong manifest Web. Ảnh và video chạy đúng ví dụ OLS 3.455,1 g ở cánh bơi 190 mm, đổi lên 200 mm cho 3.580,5 g và M2 trên đầu vào đó cho 3.577,4 g. [Manifest Web](https://palmer-penguins-lab01.vercel.app/manifest.json) · [Video demo](demo.mp4)

## Tái tạo báo cáo và video

**Bản nộp PDF** là [integration.pdf](integration.pdf). [Nguồn Markdown](integration.md) chứa văn bản và các bảng đã sinh, [layout.tex](layout.tex) dàn trang và [build.py](build.py) tạo lại bảng, hình và PDF. [figures/final](figures/final/) gồm biểu đồ vector, bản PNG cho Markdown và ảnh ứng dụng.

Dùng Python 3.12, Pandoc và XeLaTeX trên `PATH`. TeX Live đầy đủ có phông TeX Gyre Pagella, TeX Gyre Heros, toán Pagella và Latin Modern Mono. Có thể cài `pypandoc-binary==1.17` nếu máy chưa có Pandoc. Chạy từ thư mục gốc.

~~~bash
python -m pip install -r requirements.txt
python -m report.build
~~~

Tái lập phần số liệu và hình. Tệp trong `output/` là đầu ra tạm.

~~~bash
mkdir -p output/report-rebuild
python -m source.analysis.comparison --output output/report-rebuild/comparison.json
python -m source.analysis.m2_week2 --output-dir output/report-rebuild/m2
python -m report.build --refresh \
  --comparison output/report-rebuild/comparison.json \
  --m2-directory output/report-rebuild/m2
python -m source.check_week2 --notebook
~~~

Để quay lại video từ bản Web đã kiểm, cài Playwright Python và Chromium, cùng FFmpeg có bộ lọc phụ đề. Dùng [hướng dẫn dựng Web](static-deployment.md), rồi chạy từ cửa sổ lệnh khác.

~~~bash
python -m report.record_demo http://127.0.0.1:8867/ \
  --screenshot report/figures/final/web-example.png
python -m report.build
~~~

## Hồ sơ nộp

MSSV 24127058 của Tiết Trọng Khiêm có trong báo cáo tuần 1. Bìa dùng tên học phần trong đề và khoảng thời gian ghi trong issue. Tên trường, khoa, lớp, giảng viên, mã nhóm và ba MSSV còn lại được nhóm bổ sung khi có thông tin đăng ký. Đại diện xác nhận giờ nộp và đặt tên ZIP theo mẫu `Group [Group-ID].zip`.

Gói nộp gồm PDF, video, dữ liệu, mã nguồn và `requirements.txt`. Tài liệu phát cho nhóm ghi quy định về công cụ hỗ trợ ở mục 1. Codex hỗ trợ đối chiếu, viết mã kiểm tra và dàn trang. Các thành viên đọc và chịu trách nhiệm về nội dung trước lúc nộp. Issue có nhắc giáo trình *Phân tích dữ liệu* của Bùi Tiến Lên (2023). Danh mục báo cáo dẫn các nguồn đã kiểm chứng.
