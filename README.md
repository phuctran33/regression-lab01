# Dự đoán khối lượng chim cánh cụt

Đồ án Nhập môn Học máy của Nhóm 4.

Nhóm dùng Palmer Penguins để ước lượng khối lượng một cá thể khi đã có chiều dài cánh bơi, chiều dài mỏ, độ sâu mỏ (mm), loài và giới tính. Đích dự đoán là `body_mass_g` (g). Sau khi bỏ hai dòng thiếu nhãn trong 344 dòng gốc, seed 42 cho 273 mẫu train và 69 mẫu test. [Dữ liệu và giấy phép CC0](https://allisonhorst.github.io/palmerpenguins/)

[Báo cáo tiếng Anh (PDF)](report/integration.pdf) · [Bản phân tích chi tiết](report/integration.md) · [Mã nguồn LaTeX](report/latex/main.tex) · [Hướng dẫn build](report/latex/README.md) · [Đối chiếu đề bài](report/audit.md) · [Notebook](source/lab01.ipynb) · [Web demo](https://palmer-penguins-lab01.vercel.app/) · [Video demo do Nhóm 4 quay (15:58)](https://drive.google.com/file/d/1Xoy28Eo-tf4dKJQ5IrZA2FfyYbU5_crm/view?usp=sharing)

## Cài đặt và chạy

Từ thư mục gốc, dùng Python 3.11 hoặc 3.12 để tạo môi trường. Các lệnh dưới đây dùng Python 3.12 trên macOS hoặc Linux.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter lab source/lab01.ipynb
```

Trên PowerShell, tạo môi trường bằng `py -3.12 -m venv .venv` và kích hoạt với `.\.venv\Scripts\Activate.ps1`. Trong JupyterLab, chọn kernel của `.venv`, rồi chọn **Restart Kernel and Run All Cells**.

Để mở riêng ứng dụng, chạy `python -m source.present` và vào `http://127.0.0.1:8866`. Chọn mô hình, nhập số đo và bấm **Dự đoán**. Chế độ Benchmark dùng 273 mẫu train. Chế độ Khoảng cá thể dùng mô hình fit trên 218 mẫu và hiệu chỉnh trên 55 mẫu để tạo khoảng 90% hoặc 95%. [Cách xem biểu đồ và tải CSV](report/section-3-4-application.md) · [Chạy bản web tĩnh và Voilà trên Render](report/static-deployment.md)

## Kết quả

Trên cùng 69 mẫu test, OLS có MAE **256,68 g**, RMSE **307,01 g** và R² **0,8329**. Mốc trung vị train có MAE **620,29 g**. Bốn biến thể có MAE từ 252,93 đến 256,35 g và bốn CI bootstrap so với OLS đều chứa 0. CV lồng nhau và split conformal chọn biến trong phần huấn luyện riêng của mỗi lượt. Khi chỉ học từ các năm trước, OLS có MAE **254,11 g** cho 2008 và **225,42 g** cho 2009. Các phép thử dùng dữ liệu Palmer hồi cứu. [Kết quả và giới hạn trong PDF](report/integration.pdf) · [Số liệu theo ID, fold và năm](report/comparison.json)

## Tái lập và kiểm thử

```bash
python -m source.analysis.comparison
python -m unittest discover -s tests -v
python -m source.check_week2 --notebook
```

Lệnh đầu tạo lại `report/comparison.json`. Lệnh cuối chạy các CLI mô hình, bộ kiểm thử và notebook từ kernel mới. `source/` chứa notebook và mã Python, `web/` chứa bản web tĩnh, `data/` lưu CSV, `report/` lưu phân tích và `tests/` chứa các bộ kiểm tra.

## Gói nộp

Xuất mã nguồn và tài liệu từ commit đã chốt. Gói Moodle của Nhóm 4 gồm PDF tiếng Anh, dữ liệu hoặc link dữ liệu, mã nguồn hoặc link GitHub, tệp môi trường và video demo do nhóm quay. Trước khi chạy các lệnh dưới đây, tải [Group4_Lab1.mp4](https://drive.google.com/file/d/1Xoy28Eo-tf4dKJQ5IrZA2FfyYbU5_crm/view?usp=sharing) vào thư mục gốc của repository.

```bash
mkdir -p output
git archive --format=zip --output="output/Group 4.zip" HEAD
zip -0j "output/Group 4.zip" Group4_Lab1.mp4
```

## Nhóm 4

| Thành viên | Mô hình và phần phụ trách |
| --- | --- |
| Tiết Trọng Khiêm | M1 Ridge, mô tả bài toán, quy trình chia tập và độ ổn định hệ số. [Phân tích Ridge](report/ridge-m1-week2.md) |
| Nguyễn Khang Hy | M2 B-spline, so sánh mô hình và kiểm định độ cong. [Phân tích M2](report/m2_week2/M2_week2_report.md) |
| Nguyễn Đức Hưng | OLS, M3, suy luận thống kê, khoảng dự đoán và triển khai web. [Phân tích OLS/M3](report/section-3-3-evaluation.md) · [Triển khai](report/static-deployment.md) |
| Trần Thiên Phúc | EDA, M4 Huber và tích hợp notebook, ứng dụng. [EDA](report/eda-week1.md) · [Phân tích Huber](report/huber-m4-week2.md) |

[Phân tích EDA](report/eda-week1.md) · [Ghi công ảnh và phông chữ](report/figures/wildlife/credits.md)
