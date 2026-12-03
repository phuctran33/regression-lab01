# Lab 01 – Dự đoán khối lượng chim cánh cụt

Ước lượng `body_mass_g` (g) của một cá thể Palmer Penguins từ chiều dài cánh bơi, chiều dài mỏ, độ sâu mỏ (mm), loài và giới tính. CSV gốc có 344 dòng. Sau khi loại hai dòng thiếu nhãn, seed 42 chia 273 train và 69 test. Chế độ khoảng cá thể dùng 218 mẫu proper-training và 55 mẫu calibration trong train.

| Mô hình | Thành viên phụ trách |
| --- | --- |
| [OLS](source/models/ols.py), mốc bình phương tối thiểu | Nguyễn Đức Hưng, mốc chung của nhóm |
| [M1](source/models/m1.py), Ridge | Tiết Trọng Khiêm |
| [M2](source/models/m2.py), cubic B-spline | Nguyễn Khang Hy |
| [M3](source/models/m3.py), spline tự nhiên làm mượt cộng tính | Nguyễn Đức Hưng |
| [M4](source/models/m4.py), Huber | Trần Thiên Phúc, phụ trách cả EDA |

Phân công chung gồm Khiêm viết mô tả bài toán, dữ liệu và quy trình chia tập, Hy tổng hợp đánh giá các mô hình, Hưng tổng hợp phân tích thống kê, và Phúc tích hợp EDA, notebook và ứng dụng.

## Kết quả

| Benchmark · 69 mẫu test | MAE (g) | RMSE (g) | R² |
| --- | ---: | ---: | ---: |
| OLS | 256,683 | 307,005 | 0,832915 |
| M1 | 256,350 | 306,253 | 0,833733 |
| M2 | 252,934 | 308,237 | 0,831572 |
| M3 | 256,187 | 306,986 | 0,832936 |
| M4 | 255,744 | 304,673 | 0,835443 |

Mốc trung vị train có MAE 620,29 g. Cả bốn CI bootstrap theo cặp của ΔMAE so với OLS đều chứa 0. Test đã được nhóm dùng ở các giai đoạn trước. [Báo cáo khoa học và đối chiếu đề bài](report/integration.md) · [Kết quả theo ID, fold và nhóm](report/comparison.json)

## Cài đặt và chạy

Dùng Python 3.11 hoặc 3.12. Chạy từ thư mục gốc của dự án.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
jupyter lab source/lab01.ipynb
```

Dùng `python3.11` ở dòng đầu nếu dùng Python 3.11. Trên Windows PowerShell, tạo môi trường bằng `py -3.12 -m venv .venv` và kích hoạt với `.\.venv\Scripts\Activate.ps1`. Trong JupyterLab, chọn kernel của môi trường vừa tạo và chạy **Kernel → Restart Kernel and Run All Cells**.

Ứng dụng chạy riêng với `python -m source.present`. Mở địa chỉ Voilà in ra, mặc định `http://127.0.0.1:8866`. Chọn một trong năm mô hình, điền số đo và chọn loài, giới tính. **Khoảng cá thể** dùng predictor fit 218 mẫu với khoảng conformal 90% hoặc 95%. **Benchmark** dùng predictor fit 273 mẫu, có CI và PI cổ điển cho OLS. Ứng dụng có xu hướng có điều kiện, phần dư, sai số theo loài, đối chiếu thực tế–dự đoán và tải CSV. [Cách dùng và số liệu mẫu](report/section-3-4-application.md)

Để chạy bản web tĩnh trên máy, cài thêm các thư viện xử lý ảnh và phông chữ rồi phục vụ `dist/` ở localhost.

```bash
python -m pip install -r web/build-requirements.txt
python -m source.static_build
python -m http.server 8867 --bind 127.0.0.1 --directory dist
```

[Demo web tĩnh](https://palmer-penguins-lab01.vercel.app/) · [Voilà dự phòng](https://palmer-penguins-lab01.onrender.com/) · [Build, kiểm trình duyệt và cấu hình triển khai](report/static-deployment.md)

## Tái lập và kiểm thử

```bash
python -m source.analysis.comparison
python -m source.eda_statistics
python -m source.evaluation
python -m unittest discover -s tests -v
python -m source.check_week2 --notebook
```

`source.analysis.comparison` tạo lại `report/comparison.json` từ dataset và pipeline đã fit. Chạy lại khi thay dữ liệu hoặc mã chọn và đánh giá mô hình. `source.check_week2 --notebook` chạy các CLI mô hình, unit test và notebook trong kernel mới, rồi kiểm dự đoán từ cả hai chế độ. [Các phân tích riêng của Ridge, spline và Huber](report/integration.md#33-chất-lượng-dự-đoán-và-ý-nghĩa-thống-kê)

| Thư mục | Nội dung |
| --- | --- |
| `data/` | CSV gốc của Palmer Penguins |
| `source/` | Notebook, pipeline, mô hình, EDA, đánh giá, Voilà và tài nguyên UI |
| `web/` | Mã suy luận, biểu đồ và giao diện web tĩnh |
| `report/` | Kết quả tái lập, chẩn đoán theo mô hình và hướng dẫn ứng dụng |
| `tests/` | Kiểm thử Python, đối chiếu JavaScript và kiểm thử trình duyệt |

Dữ liệu do Horst, Hill và Gorman (2020) công bố theo CC0, từ nghiên cứu của Kristen Gorman và Palmer Station LTER. [Trang dữ liệu](https://allisonhorst.github.io/palmerpenguins/) · [DOI của dataset](https://doi.org/10.5281/zenodo.3960218) · [Ghi công ảnh và phông chữ](report/figures/wildlife/credits.md)
