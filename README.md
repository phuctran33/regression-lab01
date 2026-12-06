# Lab 01 – Dự đoán khối lượng chim cánh cụt

Nhóm dùng Palmer Penguins để ước lượng khối lượng một cá thể khi đã có chiều dài cánh bơi, chiều dài mỏ, độ sâu mỏ (mm), loài và giới tính. Đích dự đoán là `body_mass_g` (g). Sau khi bỏ hai dòng thiếu nhãn trong 344 dòng gốc, seed 42 cho 273 mẫu train và 69 mẫu test. [Dữ liệu và giấy phép CC0](https://allisonhorst.github.io/palmerpenguins/)

[PDF nộp Lab 01](report/integration.pdf) · [Mã nguồn LaTeX](report/latex/main.tex) · [Hướng dẫn build](report/latex/README.md) · [Ma trận đối chiếu đề bài](report/audit.md) · [Notebook](source/lab01.ipynb) · [Ứng dụng Web](https://palmer-penguins-lab01.vercel.app/) · [Video demo](report/demo.mp4)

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

## Nhóm thực hiện

| Thành viên | Mô hình và phần phụ trách |
| --- | --- |
| Tiết Trọng Khiêm | [M1 Ridge](source/models/m1.py), mô tả bài toán và quy trình chia tập |
| Nguyễn Khang Hy | [M2 cubic B-spline](source/models/m2.py), tổng hợp đánh giá các mô hình |
| Nguyễn Đức Hưng | [OLS](source/models/ols.py) và [M3 spline làm mượt](source/models/m3.py), phân tích thống kê |
| Trần Thiên Phúc | [M4 Huber](source/models/m4.py), EDA và tích hợp notebook, ứng dụng |

[Phân tích EDA](report/eda-week1.md) · [Ghi công ảnh và phông chữ](report/figures/wildlife/credits.md)
