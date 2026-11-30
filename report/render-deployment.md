# Triển khai Palmer Penguins trên Render

Nhánh `hung/render-deployment` bắt đầu từ bản đã duyệt `0dc44c0`. Ứng dụng chạy native Python 3.12.15, Voilà 0.5.13 và template Palmer. Render build một bộ fit benchmark và một bộ fit conformal cho cả năm mô hình bằng pipeline hiện có. Kernel của mỗi người dùng đọc bản fit do build tạo ra và giữ biểu mẫu riêng. Notebook nộp bài vẫn tự fit theo luồng cũ.

[Cập nhật tốc độ dự đoán và thời gian mở phiên](render-performance.md). Các số đo bên dưới ghi lại lần triển khai đầu tiên. Blueprint hiện theo nhánh `main` với deploy thủ công.

URL công khai đã xác minh bằng Chromium 159.0.8154.6 với hai phiên ẩn danh độc lập. Bản chạy trên Render là commit `f60d567fa9e1152ba385d368a2b388e322fa9d5e`, deploy `dep-dc6l3fajnfac73akqrhg`. [Mở ứng dụng](https://palmer-penguins-lab01.onrender.com/) · [Desktop](figures/render-deployment/desktop.webp) · [Mobile](figures/render-deployment/mobile.webp)

| Cấu hình | Giá trị |
| --- | --- |
| Khu vực và gói | Singapore, Free, một instance |
| Build | `python -m pip install -r requirements.txt && python -m source.presentation_cache` |
| Start | `python -m source.present --cloud` |
| Health check | `/healthz` |
| Giới hạn | Hai kernel đồng thời, một thread BLAS mỗi thư viện |
| Thu hồi phiên | Voilà gửi yêu cầu đóng phiên khi rời trang. Kernel nhàn rỗi bị dọn sau khoảng 5 phút, kiểm tra mỗi 30 giây. |

Ở chế độ cloud, launcher bind `0.0.0.0` và đọc `PORT`. Chế độ chạy offline vẫn dùng `127.0.0.1`. [Cấu hình Render](../render.yaml) · [Launcher](../source/present.py)

## Tài nguyên và an toàn

Lần thử với trình chạy gốc trên Linux amd64 qua Rosetta ghi đỉnh 619,8 MiB cho hai phiên vừa fit vừa render. Lần giới hạn cứng 512 MiB trong cùng môi trường ghi một `oom_kill`. Các số này mô tả phép đo giả lập amd64 trên máy phát triển. Sau khi chuyển fit sang build và thu gọn phần import OLS, phép đo Linux arm64 native với giới hạn 512 MiB, tắt swap, ghi đỉnh cgroup 457,1 MiB khi hai phiên dự đoán đồng thời. Tiến trình chờ trước khi mở phiên dùng tối đa 80,7 MiB. Không ghi nhận OOM ở lượt này.

Trên Render Free, hai phiên mới chạy đồng thời đạt kết quả sau 67,0 giây và 64,3 giây tính từ lúc điều hướng. Một phiên mở riêng sau đó đạt kết quả sau 23,1 giây. Đỉnh cgroup trong lúc render hai phiên là 529.367.040 byte, tương đương 504,8 MiB trên trần 512 MiB. Bộ đếm đỉnh tích lũy chạm khoảng 512 MiB khi đo ở lần mở kế tiếp. Biên bộ nhớ nhỏ ngay cả khi cả hai phiên đều kết thúc bình thường. Khởi động sau deploy mất khoảng 24 giây từ lệnh start tới lúc Render báo live. Lần đánh thức sau một chu kỳ ngủ 15 phút còn cần đo riêng.

Server chỉ phục vụ trang ứng dụng, tài nguyên Voilà cần cho trang, health check và đường kernel đã gắn với cookie của trình duyệt. Ứng dụng chỉ cho phép tập thông điệp widget của Voilà. JupyterLab, terminal, danh sách kernel và đường tải nội dung trả 404. Health check và yêu cầu thăm dò thông thường không tạo kernel. Yêu cầu mở phiên thứ ba nhận 503 cùng thời gian chờ. Cookie phiên có chữ ký và yêu cầu đóng phiên được kiểm CSRF. Các khóa môi trường ngoài danh sách dùng cho runtime không được chuyển vào kernel.

## Kiểm thử trên URL công khai

Chromium đã dự đoán với OLS và M1–M4, chuyển ba loài, đổi mức conformal 90% và 95%, chuyển hai chế độ, thao tác với thước và chú thích giải phẫu, xem biểu đồ và tải CSV. Lượt đầu dùng hai phiên độc lập ở 1366 × 768 và 390 × 844. Sau đó kiểm riêng các điều khiển trên màn hình cảm ứng mô phỏng. axe kiểm 12 trạng thái và báo 0 vi phạm tự động. Tương phản trên ảnh vẫn có trường hợp axe yêu cầu đối chiếu thủ công.

Lượt kiểm kết nối ngắt WebSocket thật sau khi kernel đã nhận số đo, giữ một lần sửa khác ở phía trình duyệt và phát lại phản hồi cũ. Ứng dụng khôi phục đúng số đo kernel chấp nhận. CSV sau khi tính lại khớp đầu vào. Đã kiểm thêm đặt lại, đổi mô hình liên tiếp và đưa tiêu điểm khi chuyển về Khoảng cá thể. Các phiên kiểm thử đóng bằng HTTP 204. Khi chạy thử culler với thời gian rút ngắn trên Linux, log xác nhận kernel nhàn rỗi bị thu hồi. [Kết quả và số đo](render-deployment-checks.json)

## Tái lập

```bash
python -m source.check_week2 --notebook
python -m source.analysis.comparison --output /tmp/palmer-comparison.json
cmp report/comparison.json /tmp/palmer-comparison.json
python tests/browser_deployment.py <URL> /tmp/palmer-cloud-proof
```

44 unit test và 14 nhóm nghiệm thu chạy thành công. `comparison.json` tái tạo khớp từng byte với baseline, dung lượng 49.330 byte, SHA-256 `f9bab94b4e82e0cd6a1149ff7c83f42ad6387774b225745efa5830de974cd503`.

Render Free có chi phí compute 0 USD và giới hạn quota của workspace. Dịch vụ có thể ngủ sau 15 phút không có lưu lượng và lần mở sau đó phải chờ Render đánh thức. [Giới hạn Render Free](https://render.com/docs/free) · [Giá Render](https://render.com/pricing)
