# Tốc độ ứng dụng trên Render

Khối lượng, khoảng dự đoán, cảnh báo và CSV xuất hiện ngay khi kernel xác nhận đầu vào và tính xong dự đoán. Biểu đồ có thông báo đang vẽ trong lúc chờ. Giao diện chỉ mở biểu đồ đã vẽ nếu phiên bản dữ liệu của hình khớp với kết quả đang hiển thị. Lỗi riêng của biểu đồ giữ lại kết quả và cho thử vẽ lại.

Render tạo sẵn hai kích thước của biểu đồ OLS mặc định cùng bộ mô hình ở bước build. Khi chạy trên cùng môi trường, ảnh PNG, tọa độ của các điểm, caption và CSV đều khớp với kết quả vẽ trực tiếp. Một phép kiểm thay hàm vẽ bằng hàm báo lỗi để xác nhận phiên mở trang lấy đúng biểu đồ đã chuẩn bị.

## Đo trực tiếp trên Render Free

Chromium 159.0.8154.6 dùng viewport 1366 × 768 và phiên mới cho mỗi bản. Giữ OLS, Khoảng cá thể 95%, loài và giới tính mặc định. Lần lượt đổi cánh bơi thành 196, 198, 199, 200 và 201 mm. Đo từ thao tác bấm **Dự đoán** đến khi thấy CSV của đầu vào mới. Cả năm CSV đã được đối chiếu lại số đo.

| Thao tác | `f60d567` | `10c8dd6` |
| --- | ---: | ---: |
| Bấm Dự đoán đến kết quả/CSV, trung vị 5 lần | 2,376 giây | 0,332 giây |
| Bấm Dự đoán đến khi thấy biểu đồ, trung vị 5 lần | — | 2,551 giây |

Số đo từng lượt của bản trước là 2,420 / 1,866 / 2,376 / 2,879 / 1,873 giây. Bản mới đo được 0,295 / 0,851 / 0,847 / 0,224 / 0,332 giây tới kết quả và 2,630 / 2,181 / 2,177 / 2,551 / 2,686 giây tới biểu đồ.

Lượt đo bản mới đi qua Playwright WebSocket routing để chặn một gói biểu đồ ở bước kiểm tiếp theo. Lượt đo bản trước kết nối trực tiếp. Bài kiểm xác nhận kết quả và CSV mới hiện trước khi gói biểu đồ được thả. Sau khi sửa tiếp từ 202 thành 203 mm, gói biểu đồ của 202 mm đã tới trình duyệt nhưng vẫn bị ẩn. Dự đoán kế tiếp tạo đúng CSV và hiển thị biểu đồ.

Phiên đầu lên kết quả sau 23,22 giây trên bản trước. Bản đang chạy có kết quả và biểu đồ ban đầu sau 37,20 giây trong lượt ngay sau deploy qua Playwright routing. Lượt Chromium kết nối trực tiếp tiếp theo cho kết quả đầu sau 20,55 giây. Số lượt còn ít để kết luận thời gian mở cả trang đã giảm. Trên Mac, khi đo riêng callback vẽ và xuất kết quả mặc định với cùng bộ mô hình đã nạp, trung vị của 5 lần giảm từ 99,2 ms xuống 2,6 ms nhờ dùng biểu đồ đã tạo lúc build. Render Free vẫn có thời gian đánh thức instance sau khi ngủ.

## Mã và dữ liệu nghiệm thu

Bản đo trên Render dùng `10c8dd62727974563691989f7f3be2c71ef96042`. 46 unit test và 14 nhóm nghiệm thu đạt trên commit này. Chromium chạy đủ năm mô hình, hai chế độ, các trang phân tích và thao tác bàn phím trên URL public và trên JupyterLab với kernel mới. axe kiểm 12 trạng thái trên mỗi môi trường, ghi 0 vi phạm tự động và một số vùng ảnh trên URL public cần đối chiếu tương phản thủ công. Trên URL public ở 390 × 844, ba lần bấm Enter liên tiếp sau khi đổi số đo đều giữ tiêu điểm ở tiêu đề kết quả cho đến khi biểu đồ hiện. Evaluation tái tạo `comparison.json` khớp từng byte, SHA-256 `f9bab94b4e82e0cd6a1149ff7c83f42ad6387774b225745efa5830de974cd503`.

Lượt ngắt WebSocket giữ được dữ liệu kernel đã nhận, bỏ qua phản hồi cũ và xuất đúng CSV sau khi kết nối lại. Hai phiên độc lập cùng cho kết quả, sau 39,76 và 38,65 giây. Bộ đếm đỉnh cgroup ghi 537.010.176 byte, xấp xỉ giới hạn 512 MiB. Phiên thứ ba nhận HTTP 503 và hai phiên kiểm thử đóng thành công với HTTP 204.

Lệnh đo và kiểm lại với Chromium headless. [Ứng dụng](https://palmer-penguins-lab01.onrender.com/)

```bash
python tests/browser_prediction_latency.py https://palmer-penguins-lab01.onrender.com/
python tests/browser_deployment.py https://palmer-penguins-lab01.onrender.com/ /tmp/palmer-sessions
python -m source.check_week2 --notebook
python -m source.analysis.comparison --output /tmp/palmer-comparison.json
cmp report/comparison.json /tmp/palmer-comparison.json
```
