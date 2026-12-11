# Đối chiếu báo cáo Lab 01

Báo cáo đối chiếu đề *Machine Learning – Lab 01: Linear Regression Project*, bản 3 trang, mục 1–5. Số trang dưới đây tính từ bìa của PDF. Đề quy định nội dung và gói nộp. Trọng số trong bảng do nhóm tự đặt để rà báo cáo. [Bản PDF](integration.pdf) · [Nguồn LaTeX](latex/main.tex)

| Tiêu chí | Nội dung và bằng chứng | Trang PDF | Tự chấm |
| --- | --- | ---: | ---: |
| 3.1 · Bài toán, động lực và dữ liệu | Đích liên tục theo gam, năm biến đầu vào, phạm vi áp dụng. Nguồn CC0, thống kê thiếu, phân phối, đảo dấu tương quan, kiểm định và ablation. [EDA](eda-week1.md) | 4–7 | 15/15 |
| 3.2 · Thiết kế mô hình | Năm mô hình cho bốn thành viên. OLS, Ridge, hồi quy trên B-spline, spline cộng tính làm mượt và Huber có công thức, lý do thiết kế, quy trình fit và cấu hình. [Mã mô hình](../source/models/) | 8–9 | 25/25 |
| 3.3 · Đánh giá và diễn giải | MAE, MSE, RMSE, R², hai mốc hằng và cùng 69 ID. CV lồng nhau, bootstrap theo cặp, hệ số, phần dư, tác động của phạt, độ cong, hiệu chỉnh khoảng và kiểm tra theo năm. Trừ 1 điểm tự chấm vì tập test đã được xem khi phát triển. [Hiện vật thực nghiệm](comparison.json) | 10–16, 19 | 34/35 |
| 3.4 · Ứng dụng | Luồng tích hợp pipeline Python và predictor JavaScript, kiểm tra đầu vào, hai chế độ, dự đoán, xu hướng, kiểm chứng khoảng theo ID và CSV. Ba ảnh từ bản web công khai minh họa giao diện, đồ thị xu hướng và ca ngoài khoảng. [Ứng dụng](https://palmer-penguins-lab01.vercel.app/) · [Cách sử dụng và kiểm tra](section-3-4-application.md) · [Video](demo.mp4) | 17–18 | 15/15 |
| 1 và 4 · Báo cáo, tài liệu tham khảo, hồ sơ nộp | PDF 20 trang, mẫu HCMUS gốc, 8 hình, 11 bảng, 16 mục tham khảo. Repository có CSV, mã, tệp môi trường và video. Trừ 2 điểm tự chấm cho những mục đăng ký và bàn giao cần xác nhận. [Build báo cáo](latex/README.md) | 1–3, 19–20 | 8/10 |
| **Tổng tự chấm** | Điểm dùng cho rà soát nội bộ. | | **97/100** |

## Kiểm tra đã chạy

- CSV có cùng 344 hàng, 8 cột và giá trị khi đọc bằng pandas với dữ liệu phát hành v0.1.0 của Palmer Penguins. Chạy lại benchmark, CV, bootstrap, split conformal và đánh giá theo năm cho `comparison.json` trùng từng byte, kể cả ID và dự đoán theo hàng. Các bảng có cùng số liệu sau làm tròn. [CSV trong repository](../data/penguins.csv) · [Dữ liệu gốc](https://github.com/allisonhorst/palmerpenguins/tree/v0.1.0/inst/extdata)
- Năm CLI mô hình, 53 unit test và notebook chạy từ kernel sạch đều đạt. Chạy lại phân tích M2 cho cùng kết quả kiểm định độ cong. M3 có 245 lượt fit ứng viên hội tụ, tối đa 190 vòng. [Notebook](../source/lab01.ipynb) · [Kịch bản kiểm thử](../source/check_week2.py) · [Phân tích M2](../source/analysis/m2_week2.py)
- Đối chiếu 4.480 đầu vào giữa Python và JavaScript bằng 175.410 phép so sánh. Sai khác tuyệt đối lớn nhất khoảng 3,64 × 10⁻¹² g. Chạy Chromium trên bản công khai `bf95216` để kiểm lượt đổi đầu vào, đổi mô hình, hai mức bao phủ, màn hình theo năm và CSV. Video 48,4 giây khớp ví dụ. Metadata của PDF và manifest web ghi cùng SHA-256 của hiện vật thực nghiệm. [Bộ đối chiếu](../tests/static_parity.mjs) · [Manifest](https://palmer-penguins-lab01.vercel.app/manifest.json)
- Biên dịch bằng pdfLaTeX qua `latexmk`. Kiểm toàn bộ 20 trang đã render, gồm font tiếng Việt, công thức, header/footer, bảng, biểu đồ vector và ảnh chụp Chromium. Không còn tham chiếu treo, chữ tràn lề, trang trắng hoặc cảnh báo bố cục. Bản build từ thư mục tách riêng khớp văn bản và hình ảnh từng trang. [Hướng dẫn build](latex/README.md)

## Đăng ký và bàn giao

MSSV 24127058 của Tiết Trọng Khiêm có trong tài liệu Lab 01. MSSV 24127174 của Nguyễn Đức Hưng và 24127506 của Trần Thiên Phúc đã được đối chiếu với tài liệu học tập hiện có. Nhóm xác nhận Nguyễn Khang Hy có MSSV 24127280 và mã nhóm trên Moodle là 4. Lớp học, tên giảng viên hướng dẫn và người đại diện nộp chưa được xác minh. Issue phân công ghi việc chốt thông tin đăng ký trên Moodle. [Phân công bàn giao](https://github.com/phuctran33/regression-lab01/issues/23)

Đề yêu cầu một đại diện nộp gói `Group [Group-ID].zip` kèm PDF, video, dữ liệu, mã nguồn và tệp môi trường. Bản PDF dùng Codex hỗ trợ đối chiếu số liệu, biên tập và dàn trang. Mục 1 của đề yêu cầu nhóm rà và điều chỉnh phần có dùng công cụ hỗ trợ trước khi nộp. [PDF](integration.pdf) · [Video](demo.mp4) · [Môi trường Python](../requirements.txt)
