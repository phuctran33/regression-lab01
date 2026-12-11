# 3.4 Ứng dụng dự đoán khối lượng

Dùng bản web công khai hoặc chạy `python -m source.present` và mở `http://127.0.0.1:8866`. Giao diện tương ứng nằm ở mục 5 của notebook. [Ứng dụng công khai](https://palmer-penguins-lab01.vercel.app/) · [Video demo của Nhóm 4](https://drive.google.com/file/d/1Xoy28Eo-tf4dKJQ5IrZA2FfyYbU5_crm/view?usp=sharing) · [Notebook](../source/lab01.ipynb) · [Cài đặt](../README.md#cài-đặt-và-chạy)

### Tích hợp mô hình

- Jupyter và Voilà truyền dữ liệu từ widget tới pipeline Python đã fit, gồm điền khuyết, mã hóa loài và giới tính, biến đổi số đo và ước lượng khối lượng. [Notebook](../source/lab01.ipynb) · [Pipeline](../source/modeling.py)
- Bản Vercel xuất 10 predictor ở bước build. `models.json` giữ tham số tiền xử lý, hệ số hoặc đa thức spline, bán kính conformal và tham số khoảng cổ điển của OLS. `evidence.json` cung cấp dữ liệu biểu đồ và kết quả đối chiếu. JavaScript dùng các tệp này để tính tại trình duyệt. Tab đã tải đủ tài nguyên có thể dự đoán và xuất CSV khi mất mạng. [Mã xuất](../source/static_export.py) · [Suy luận trình duyệt](../web/inference.mjs) · [Manifest bản triển khai](https://palmer-penguins-lab01.vercel.app/manifest.json)

### Dự đoán một cá thể

1. Chọn loài, giới tính và nhập ba số đo bằng mm. Năm cá thể mẫu gồm mẫu gần trung vị số đo của từng loài, mẫu nhẹ nhất và mẫu có cánh bơi dài nhất trong các hàng train đủ đầu vào. Có thể sửa bằng ô nhập hoặc thanh trượt. Điểm đo trên ảnh liên kết với ô tương ứng. Ứng dụng nhận cả `44,7` và `44.7`, kiểm tra bước đo và giới hạn của toàn bộ train.
2. Chọn mô hình và chế độ rồi bấm **Dự đoán**. Nếu số đo vượt miền quan sát của loài trong tập fit đang dùng, kết quả kèm cảnh báo. Ví dụ cánh bơi Gentoo 197 mm vẫn nhập được, còn dải quan sát của Gentoo trong proper-training là 203–230 mm.
3. Dùng **Tải CSV** để lưu đầu vào, mô hình, chế độ, cỡ mẫu, khối lượng, loại khoảng, hai cận, độ bao phủ, chỉ số và cảnh báo của lượt dự đoán. Sau khi sửa đầu vào, bấm **Dự đoán** để cập nhật biểu đồ và CSV. **Đặt lại** trở về ví dụ OLS ở mức 95%. [Màn hình laptop](figures/wildlife/desktop.png) · [Màn hình điện thoại](figures/wildlife/mobile.webp)

### Hai chế độ

| Chế độ | Kết quả |
| --- | --- |
| Khoảng cá thể | Chọn biến, cấu hình và fit trên 218 mẫu. Dùng 55 mẫu riêng để hiệu chỉnh khoảng conformal 90% hoặc 95%. |
| Benchmark | Dự đoán từ mô hình fit trên 273 mẫu. OLS có thêm CI 95% cho trung bình và PI 95% cho cá thể. |

Mặc định, OLS dự đoán **3.571,7 g** với khoảng conformal 95% **2.935,5–4.208,0 g**. Khoảng chứa khối lượng thật của **67/69** cá thể test. Tỷ lệ theo từng nhóm chỉ có ý nghĩa mô tả trong mẫu này. [Số liệu theo mô hình và mức bao phủ](comparison.json)

### Tab Dự đoán cá thể

- **Xu hướng** thay một trong năm đầu vào và giữ cố định bốn biến còn lại. Bật **Hiện các đường dự đoán** để chồng năm mô hình. Với biến số đo có thêm ô chênh lệch M3 trừ OLS.
- **Phần dư** vẽ histogram của thực tế trừ dự đoán trên 69 cá thể test. Trị dương là dự đoán thấp.
- **Sai số theo loài** vẽ hộp sai số tuyệt đối của ba loài. Vạch trong hộp là trung vị.
- **Thực tế và dự đoán** đặt từng ID cạnh đường $y=x$. Điểm dưới đường chéo là dự đoán thấp. Biểu đồ hiển thị MAE, RMSE và R².

### Tab So sánh mô hình

Trong **Khoảng cá thể**, đối chiếu năm dự đoán cùng hai cận cho cùng đầu vào trên một trục gam. Dùng bảng để đọc độ rộng, bao phủ test và MAE. Trong **Benchmark**, xem bốn CI bootstrap 95% của ΔMAE so với OLS. Mở bảng chỉ số test, CV cố định, CV lồng nhau hoặc MAE theo năm để xem số liệu. [Ảnh Benchmark](figures/final/web-compare-benchmark.png)

### Tab Kiểm chứng khoảng

Dùng chế độ **Khoảng cá thể** để mở hai mục.

- **Cá thể test** sắp 69 ID theo dự đoán tăng dần. Chọn ID để đọc giá trị thật, dự đoán, hai cận và trạng thái trong khoảng. Bảng **Theo loài** ghi số trong khoảng trên cỡ mẫu của từng loài. M2 ở 90% có cận dưới 3.445,3 g cho ID 119, trong khi khối lượng thật là 3.325,0 g. [Ảnh kiểm chứng](figures/final/web-coverage.png)
- **Bao phủ và độ rộng** đối chiếu 10 tổ hợp mô hình và mức mục tiêu. Trục ngang là độ rộng khoảng theo gam. Trục đứng là tỷ lệ bao phủ thực nghiệm.

### Tab Phương pháp

Theo dõi 218 mẫu chọn biến và fit, 55 mẫu hiệu chỉnh và 69 mẫu test. Biểu đồ sắp 55 sai số tuyệt đối theo hạng. Bảng cho đọc ID, hạng và sai số tương ứng. Mức 90% lấy hạng 51, mức 95% lấy hạng 54. Với M2 ở 95%, hạng 54 cho bán kính 680,0 g. Khi dùng Benchmark, có thể bấm **Chuyển sang Khoảng cá thể** ở tab Kiểm chứng khoảng hoặc Phương pháp. [Ảnh hiệu chỉnh](figures/final/web-calibration-rank.png)

### Điều khiển chung

Chọn **Điểm dữ liệu**, dùng phím mũi tên hoặc chạm lên biểu đồ để đọc từng điểm. **Ghim điểm** giữ ID khi mở rộng hình. Nhấn **Esc** để quay về nút mở hình. Bảng số liệu và mục **Tra cứu thuật ngữ thống kê** giúp đọc kết quả. [Nguồn và giấy phép ảnh](figures/wildlife/credits.md)

### Hai lượt thử nhanh

- Trong **Khoảng cá thể**, đổi chiều dài mỏ mặc định sang 44,7 mm. OLS dự đoán 3.574,2 g. Sau đó chọn M2 và mở **Kiểm chứng khoảng**. Chuyển 90% lên 95% làm số mẫu trong khoảng tăng từ 62 lên 68 trên cùng 69 cá thể test.
- Trong **Benchmark**, nhập Adelie cái với cánh bơi 190 mm, mỏ dài 38,5 mm và sâu 17,9 mm. OLS cho 3.469,9 g. Bật **Hiện các đường dự đoán** ở mục Xu hướng, tăng riêng cánh bơi lên 205 mm rồi dự đoán lại. OLS và M3 cho lần lượt 3.664,5 và 3.664,7 g. [Tính CI và PI cho ví dụ OLS](section-3-3-evaluation.md#khoảng-cho-trung-bình-và-cho-một-cá-thể)

### Kiểm tra bản công khai

Chromium đã kiểm đủ năm mô hình ở hai chế độ trên phiên bản `bf95216`. Bộ kiểm tra đối chiếu 26 tệp với manifest, dùng 4.480 đầu vào để thực hiện 175.410 phép so sánh Python và JavaScript. Sai khác lớn nhất là 3,64 × 10⁻¹² g. Các lượt thử gồm dữ liệu nhập sai, hai mức mục tiêu, tải CSV, cảnh báo theo loài, điện thoại, thu phóng 200%, giao diện giảm chuyển động và 5 hoặc 10 phiên độc lập. Tab đã tải đủ tài nguyên vẫn dự đoán và xuất CSV khi mất mạng. [Kịch bản kiểm tra](../tests/browser_static.py)
