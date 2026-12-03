# M1 · Ridge Regression

**Phụ trách** Tiết Trọng Khiêm (TV1, 24127058)

M1 kiểm tra hai câu hỏi. Phạt L2 làm hệ số ổn định hơn bao nhiêu khi các đầu vào có tương quan? Sai số dự đoán có giảm so với OLS trên cùng 69 mẫu test không? Cả hai mô hình dùng chung năm đầu vào và cùng tiền xử lý. [Dữ liệu và cách chia tập](integration.md#31-bài-toán-và-dữ-liệu)

## Chọn alpha trên train

Ridge tối thiểu hóa tổng bình phương phần dư cộng $\alpha\lVert\beta\rVert_2^2$, với hệ số chặn miễn phạt. Ba số đo được chuẩn hóa trước khi phạt, còn các biến giả giữ thang 0–1. Cùng một alpha có thể tác động khác nhau lên hai kiểu biến do độ phân tán của chúng khác nhau.

Pipeline điền thiếu, chuẩn hóa và mã hóa lại trong từng fold. Chọn alpha theo MAE trung bình trên năm fold xáo trộn với seed 42, rồi fit lại trên toàn bộ 273 mẫu train. SD là độ lệch chuẩn mẫu giữa các fold.

| Alpha | MAE CV (g) | SD (g) |
| ---: | ---: | ---: |
| 0,01 | 225,585 | 17,188 |
| **0,1** | **225,579** | **17,155** |
| 1 | 227,017 | 16,252 |
| 10 | 241,581 | 13,908 |
| 100 | 311,637 | 19,503 |

Alpha 0,1 đứng đầu với chênh lệch 0,006 g so với 0,01. Các số này thuộc CV phát triển vì chính năm fold dùng để chọn cấu hình. [Bảng chọn alpha](m1-week2/alpha_cv.csv) · [Đủ bốn metric CV của OLS và M1](m1-week2/cv_summary.csv)

## Đa cộng tuyến và hệ số

Pearson trên train là 0,651 giữa chiều dài cánh bơi và chiều dài mỏ, −0,573 giữa chiều dài cánh bơi và độ sâu mỏ, và −0,226 giữa hai số đo mỏ. VIF từ hồi quy phụ có hệ số chặn cho thấy chỉ báo Gentoo trùng lặp thông tin nhiều nhất với các biến còn lại (15,74). Ridge dùng cùng ma trận thiết kế, vì vậy VIF mô tả dữ liệu đầu vào còn ổn định hệ số cần được kiểm tra qua các lần fit. [Ma trận Pearson](m1-week2/pearson_train.csv) · [VIF của sáu cột](m1-week2/vif_train.csv)

![Đường hệ số Ridge theo alpha trên tập train](m1-week2/coefficient-path.png)

Đường đứt ngang là hệ số OLS. Vạch dọc đánh dấu alpha 0,1. Chuẩn L2 của nhóm hệ số dốc giảm từ 1.245,82 ở alpha 0,01 xuống 480,08 ở alpha 100. Ở alpha 0,1, chuẩn L2 là 1.226,82 so với 1.248,00 của OLS. Một số hệ số riêng vẫn tăng về trị tuyệt đối, chẳng hạn chiều dài cánh bơi và chỉ báo Chinstrap. [Bảng hệ số theo từng alpha](m1-week2/coefficient_path.csv)

| Cột sau tiền xử lý | Hệ số OLS | Hệ số M1 | SD OLS | SD M1 |
| --- | ---: | ---: | ---: | ---: |
| Chiều dài cánh bơi | 183,85 | 189,02 | 14,97 | 14,62 |
| Chiều dài mỏ | 89,52 | 92,44 | 28,94 | 28,46 |
| Độ sâu mỏ | 147,70 | 142,61 | 18,71 | 18,28 |
| Chinstrap | −227,57 | −235,19 | 60,08 | 58,53 |
| Gentoo | 1.128,31 | 1.103,18 | 72,85 | 69,96 |
| Đực | 411,12 | 410,07 | 15,67 | 15,03 |

Hệ số chặn OLS là 3.643,31 g và M1 là 3.654,61 g. Hệ số số đo tính bằng g trên một SD train. Hệ số biến giả tính bằng g so với Adelie hoặc `female`, giữ các biến khác cố định. Hệ số số đo của mỗi fold được quy đổi về cùng SD train để đối chiếu. M1 giảm SD ở cả sáu cột, với mức giảm nhỏ. Các fold huấn luyện chồng lấn, nên SD mô tả sự dao động giữa fold. Kiểm định t và F cổ điển của OLS đòi hỏi cách suy luận khác với ước lượng có phạt của Ridge. [Hệ số và SD](m1-week2/coefficients.csv) · [Biểu đồ hệ số](m1-week2/coefficients.png)

## Sai số trên test

| Mô hình | MAE (g) | MSE (g²) | RMSE (g) | R² |
| --- | ---: | ---: | ---: | ---: |
| OLS | 256,683 | 94.252,10 | 307,005 | 0,832915 |
| M1, alpha 0,1 | 256,350 | 93.790,88 | 306,253 | 0,833733 |
| Mốc M1 tuần 1, alpha 1 | 254,103 | 91.068,83 | 301,776 | 0,838558 |

Mốc alpha 1 có MAE test thấp hơn cấu hình đã chọn 2,25 g. Alpha 0,1 vẫn là cấu hình benchmark theo tiêu chí chọn trước trên train. Với 2.000 lượt bootstrap ghép cặp theo ID test, chênh lệch MAE M1 − OLS là **−0,33 g** với CI 95% **[−1,04 đến 0,42] g**. Khoảng chứa 0, nên lần chia này chưa cho thấy Ridge giảm MAE rõ rệt. Bootstrap mô tả độ bất định trên tập test với hai mô hình đã fit. [Dự đoán theo ID](m1-week2/test_predictions.csv) · [Kết quả bootstrap](m1-week2/bootstrap.csv)

![Thực tế và dự đoán của OLS và M1 trên cùng thang đo](m1-week2/actual-predicted.png)

Chênh lệch tuyệt đối giữa hai dự đoán trung bình 2,35 g và lớn nhất 8,66 g. Phần dư M1 (thực tế trừ dự đoán) có trung bình −17,50 g, với biên −659,76 đến 640,40 g. Trên test, MAE của M1 là 224,70 g ở 29 cá thể cái và 278,10 g ở 36 cá thể đực. Nhóm bốn mẫu thiếu giới tính có MAE 290,10 g. Sai số ở nhóm ít mẫu chỉ dùng để mô tả. [Phần dư theo dự đoán](m1-week2/residuals.png) · [Sai số theo nhóm của cả hai mô hình](m1-week2/group_errors.csv)

## Tái lập

Chạy từ thư mục gốc sau khi cài môi trường. `--baseline` tái lập alpha 1 của tuần 1. `--select-alpha` in CV trên train. Lệnh mặc định chọn alpha rồi đánh giá trên test. [Cài đặt chung](../README.md#cài-đặt-và-chạy)

```bash
python -m source.models.m1 --baseline
python -m source.models.m1 --select-alpha
python -m source.models.m1
python -m source.ridge_evaluation --details --output-dir output/ridge
python -m unittest discover -s tests -p test_ridge_week2.py -v
```

`--details` lưu thêm số liệu từng fold vào `details/`. Bộ số liệu đi kèm ghi ID, seed, phiên bản thư viện, hash dữ liệu và mã. [Bốn chỉ số test](m1-week2/test_metrics.csv) · [Thông tin tái lập](m1-week2/metadata.json)

## Tài liệu tham khảo

- James, Witten, Hastie, Tibshirani và Taylor (2023), chương 5 về lấy mẫu lại và chương 6 về Ridge. [An Introduction to Statistical Learning with Applications in Python](https://www.statlearning.com/resources-python)
- Các API dùng để tái lập. [Ridge](https://scikit-learn.org/1.8/modules/generated/sklearn.linear_model.Ridge.html) · [GridSearchCV](https://scikit-learn.org/1.8/modules/generated/sklearn.model_selection.GridSearchCV.html) · [Bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)
