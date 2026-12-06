# 3.4 Ứng dụng dự đoán khối lượng

Dùng bản web công khai hoặc chạy `python -m source.present` và mở `http://127.0.0.1:8866`. Giao diện tương ứng nằm ở mục 5 của notebook. [Ứng dụng công khai](https://palmer-penguins-lab01.vercel.app/) · [Cài đặt](../README.md#cài-đặt-và-chạy)

### Tích hợp mô hình

- Jupyter và Voilà truyền dữ liệu từ widget tới pipeline Python đã fit, gồm điền khuyết, mã hóa loài và giới tính, biến đổi số đo và ước lượng khối lượng. [Notebook](../source/lab01.ipynb) · [Pipeline](../source/modeling.py)
- Bản Vercel xuất 10 predictor ở bước build. `models.json` giữ tham số tiền xử lý, hệ số hoặc đa thức spline, bán kính conformal và tham số khoảng cổ điển của OLS. `evidence.json` cung cấp dữ liệu biểu đồ và kết quả đối chiếu. JavaScript dùng các tệp này để tính tại trình duyệt. Tab đã tải đủ tài nguyên có thể dự đoán và xuất CSV khi mất mạng. [Mã xuất](../source/static_export.py) · [Suy luận trình duyệt](../web/inference.mjs) · [Manifest bản triển khai](https://palmer-penguins-lab01.vercel.app/manifest.json)

### Dự đoán một cá thể

1. Chọn loài, giới tính và nhập ba số đo bằng mm. Có thể bắt đầu từ một cá thể mẫu trong train rồi sửa số đo trực tiếp hoặc dùng thước. Chấp nhận cả `44,7` và `44.7`. Ô nhập báo lỗi nếu giá trị sai định dạng, bước đo hoặc nằm ngoài giới hạn của toàn bộ train.
2. Chọn mô hình và chế độ rồi bấm **Dự đoán**. Nếu số đo vượt miền quan sát của loài trong tập fit đang dùng, kết quả kèm cảnh báo. Ví dụ cánh bơi Gentoo 197 mm vẫn nhập được, còn dải quan sát của Gentoo trong proper-training là 203–230 mm.
3. Dùng **Tải CSV** để lưu đầu vào, mô hình, chế độ, khối lượng và hai cận khi có. Sau khi sửa đầu vào, bấm **Dự đoán** để cập nhật CSV. **Đặt lại** trở về ví dụ OLS mặc định. [Màn hình laptop](figures/wildlife/desktop.png) · [Màn hình điện thoại](figures/wildlife/mobile.webp)

### Hai chế độ

| Chế độ | Kết quả |
| --- | --- |
| Khoảng cá thể | Chọn biến, cấu hình và fit trên 218 mẫu. Dùng 55 mẫu riêng để hiệu chỉnh khoảng conformal 90% hoặc 95%. |
| Benchmark | Dự đoán từ mô hình fit trên 273 mẫu. OLS có thêm CI 95% cho trung bình và PI 95% cho cá thể. |

Mặc định, OLS dự đoán **3.571,7 g** với khoảng conformal 95% **2.935,5–4.208,0 g**. Khoảng chứa khối lượng thật của **67/69** cá thể test. Tỷ lệ theo từng nhóm chỉ có ý nghĩa mô tả trong mẫu này. [Số liệu theo mô hình và mức bao phủ](comparison.json)

### Đọc các biểu đồ

| Mục | Cách đọc |
| --- | --- |
| Dự đoán cá thể | Đường xu hướng thay một biến và giữ bốn biến còn lại cố định. Có thể xem thêm histogram phần dư, sai số tuyệt đối theo loài hoặc thực tế–dự đoán với đường $y=x$. |
| So sánh mô hình | Đối chiếu năm khoảng trên cùng trục gram. Ở Benchmark, xem chỉ số hồi quy, CV lồng nhau có chọn biến, CI bootstrap và MAE khi dự đoán năm sau bằng dữ liệu các năm trước. [Video demo](demo.mp4) |
| Kiểm chứng khoảng | Chọn một ID để đọc giá trị thực, dự đoán và hai cận. Ví dụ M2 mức 90% dự đoán cận dưới 3.445,3 g cho ID 119, trong khi khối lượng thật là 3.325,0 g. [Ảnh từ bản web công khai](figures/final/web-coverage.png) |
| Phương pháp | Theo dõi 218 mẫu chọn và fit, 55 mẫu hiệu chỉnh và 69 mẫu test. Mức 90% lấy hạng 51, mức 95% lấy hạng 54. Danh sách biến chọn và phạm vi đánh giá hiện cùng sơ đồ. |

Chọn **Điểm dữ liệu** hoặc dùng phím mũi tên để đọc từng điểm. **Ghim điểm** giữ ID khi mở rộng hình. Nhấn **Esc** để quay về nút mở hình. [Nguồn và giấy phép ảnh](figures/wildlife/credits.md)

### Hai lượt thử nhanh

- Trong **Khoảng cá thể**, đổi chiều dài mỏ mặc định sang 44,7 mm. OLS dự đoán 3.574,2 g. Sau đó chọn M2 và mở **Kiểm chứng khoảng**. Chuyển 90% lên 95% làm số mẫu trong khoảng tăng từ 62 lên 68 trên cùng 69 cá thể test.
- Trong **Benchmark**, nhập Adelie cái với cánh bơi 190 mm, mỏ dài 38,5 mm và sâu 17,9 mm. OLS cho 3.469,9 g. Bật **Hiện các đường dự đoán** ở mục Xu hướng, tăng riêng cánh bơi lên 205 mm rồi dự đoán lại. OLS và M3 cho lần lượt 3.664,5 và 3.664,7 g. [Tính CI và PI cho ví dụ OLS](section-3-3-evaluation.md#khoảng-cho-trung-bình-và-cho-một-cá-thể)

### Kiểm tra bản công khai

Chromium đã kiểm đủ năm mô hình ở hai chế độ trên phiên bản `bf95216`. Bộ kiểm tra đối chiếu 26 tệp với manifest và 175.410 giá trị tính trong trình duyệt với kết quả Python. Sai khác lớn nhất là 3,64 × 10⁻¹² g. Các lượt thử bao gồm nhập sai định dạng, đổi mô hình, hai mức bao phủ, tải CSV, cảnh báo theo miền loài trên điện thoại và dự đoán sau khi ngắt mạng. [Kịch bản kiểm tra](../tests/browser_static.py)
