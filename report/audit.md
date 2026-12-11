# Đối chiếu báo cáo hồi quy với đề bài

Bản tiếng Anh được đối chiếu với đề *Linear Regression Project* của
học phần Nhập môn Học máy, bản 3 trang, mục 1–5. Đề quy định các
yêu cầu nhưng không công bố trọng số. Bảng dùng thang tự rà của
nhóm và số trang tính từ bìa. [PDF tiếng Anh](integration.pdf) ·
[Bản Markdown chi tiết](integration.md) · [Nguồn LaTeX](latex/main.tex)

| Tiêu chí | Bằng chứng trong bản tiếng Anh | Trang PDF | Tự chấm |
| --- | --- | ---: | ---: |
| 3.1 · Bài toán, động lực và dữ liệu | Dự đoán khối lượng theo gam từ ba số đo, loài và giới tính. Có nguồn CC0, kiểm dữ liệu thiếu, phân phối, tương quan, đảo dấu Simpson và lý do chọn năm biến. [EDA](eda-week1.md) | 3–7 | 15/15 |
| 3.2 · Thiết kế mô hình | Năm mô hình cho bốn thành viên. OLS, Ridge, B-spline, spline cộng tính và Huber đều có công thức, mục tiêu, biện luận thiết kế và cấu hình. [Mã mô hình](../source/models/) | 6–9 | 25/25 |
| 3.3 · Đánh giá và diễn giải | MAE, MSE, RMSE, R², hai baseline hằng, cùng 69 ID, nested CV, bootstrap theo cặp, hệ số, phần dư, độ nhạy, khoảng dự đoán và đánh giá theo năm. Trừ 2 điểm tự rà vì nhóm đã xem kết quả test trong quá trình phát triển. [Số liệu](comparison.json) | 9–16, 19 | 33/35 |
| 3.4 · Ứng dụng | Web nhận dữ liệu mới, chạy năm mô hình, có hai chế độ và bốn tab. Báo cáo mô tả biểu đồ, kiểm chứng khoảng, hiệu chỉnh, CSV và tích hợp Python–JavaScript. [Web](https://palmer-penguins-lab01.vercel.app/) · [Hướng dẫn](section-3-4-application.md) | 16–19 | 15/15 |
| 1 và 4 · Báo cáo, nguồn và hồ sơ nộp | PDF HCMUS 20 trang, 12 bảng, 9 hình, 16 tài liệu tham khảo. Có CSV, mã nguồn và tệp môi trường. [Video gốc của Nhóm 4](https://drive.google.com/file/d/1Xoy28Eo-tf4dKJQ5IrZA2FfyYbU5_crm/view?usp=sharing) có âm thanh, dài 15 phút 58 giây. [Build PDF](latex/README.md) · [Chuẩn bị ZIP](../README.md#gói-nộp) | 1–3, 19–20 | 10/10 |
| **Tổng theo bằng chứng hiện có** | Tập test đã được xem khi phát triển. | | **98/100** |

## Kiểm tra bản tiếng Anh

- CSV trong repo khớp với dữ liệu Palmer Penguins v0.1.0 khi đọc bằng pandas. Bản chạy lại của benchmark, CV, bootstrap, split conformal và đánh giá theo năm khớp từng byte với `comparison.json`. Bản Markdown giữ đủ 18 khối số liệu. [CSV](../data/penguins.csv) · [Nguồn công khai](https://github.com/allisonhorst/palmerpenguins/tree/v0.1.0/inst/extdata)
- Năm CLI mô hình, 53 unit test và notebook từ kernel sạch đều đạt. Notebook thực thi cả năm predictor qua widget. [Notebook](../source/lab01.ipynb) · [Kịch bản kiểm tra](../source/check_week2.py)
- Chromium kiểm 26 tệp công khai, các tab, CSV, dự đoán offline, giao diện điện thoại và nhiều phiên độc lập. Trên 4.480 đầu vào, 175.410 phép so sánh Python và JavaScript có sai khác tối đa khoảng 3,64 × 10⁻¹² g. [Kịch bản Chromium](../tests/browser_static.py) · [Manifest web](https://palmer-penguins-lab01.vercel.app/manifest.json)
- Dàn trang theo mẫu HCMUS với thân bài 12 pt. Tên, MSSV, tên học phần và hai giảng viên nằm trên bìa. Biểu đồ thực nghiệm dùng tiếng Anh và các ảnh ứng dụng chụp giao diện thật. [Hướng dẫn dựng PDF](latex/README.md)

## Hồ sơ nộp

Đại diện Nhóm 4 chuẩn bị gói ZIP theo tên quy định trên Moodle,
gồm PDF, dữ liệu hoặc link, mã nguồn hoặc link, tệp môi trường
và video demo do nhóm tự quay. Bản PDF liên kết trực tiếp tới web và video của nhóm.
Tệp video trong gói nộp là `Group4_Lab1.mp4`. [Tệp môi trường](../requirements.txt) ·
[Phân công bàn giao](https://github.com/phuctran33/regression-lab01/issues/23)

Mục 1 của đề yêu cầu nhóm rà soát phần biên tập có hỗ trợ công cụ.
Báo cáo ghi việc dùng Codex cho đối chiếu số liệu, biên tập, dịch
và dàn trang.
