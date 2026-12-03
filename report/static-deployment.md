# Ứng dụng web tĩnh và Voilà

Bản web tĩnh tải các hệ số, phép biến đổi đã fit và số liệu đánh giá do Python xuất. JavaScript tính dự đoán, khoảng và xu hướng ngay trong tab. Sau khi tải xong, tab đang mở tiếp tục dự đoán và xuất CSV khi mất mạng. Ảnh loài chưa được tải cần kết nối lần đầu. Trình duyệt tải mã, mô hình, số liệu và phông chữ từ thư mục phiên bản chứa hash. Manifest ghi thứ tự biến, ID chia tập, phiên bản thư viện và SHA-256 của tệp. [Mã build](../source/static_build.py) · [Manifest công khai](https://palmer-penguins-lab01.vercel.app/manifest.json)

## Tái lập trên máy

Từ thư mục gốc với Python 3.11 hoặc 3.12, chạy các lệnh sau. Build cần `report/comparison.json` khớp dấu vân tay của dữ liệu, mã thí nghiệm và phiên bản thư viện. Bản chạy tại máy hỗ trợ thư mục giải nén không có `.git`, với `sourceSHA` ghi `unknown`. Cờ `--vercel` cần một Git checkout sạch và tạo `.vercel/output/` để làm tệp phát hành. [Hướng dẫn cài cơ bản](../README.md#cài-đặt-và-chạy)

```bash
python -m pip install -r requirements.txt -r web/build-requirements.txt
python -m source.analysis.comparison
python -m source.static_build
python -m http.server 8867 --bind 127.0.0.1 --directory dist
```

Các kiểm tra sau dùng Node.js, Playwright Python và Chromium. Với axe-core, thêm `--axe` và đường dẫn `axe.min.js` vào lệnh web tĩnh. Bộ kiểm Voilà yêu cầu đường dẫn axe-core. Tạo thư mục đầu ra tùy địa chỉ máy đang dùng.

```bash
python -m pip install playwright
python -m playwright install chromium
python -m tests.static_golden output/golden
node tests/static_parity.mjs output/golden/models.json output/golden/golden.json
python tests/browser_static.py http://127.0.0.1:8867 output/golden/golden.json output/playwright/static
python tests/browser_prediction.py http://127.0.0.1:8866 --presentation --axe /path/to/axe.min.js
```

Bộ đối chiếu kiểm 4.480 đầu vào, gồm hàng train/test, dữ liệu thiếu, category lạ và điểm sát mốc hoặc ngoài miền spline. Các phép kiểm đối chiếu dự đoán điểm, CI/PI của OLS, khoảng conformal, bán kính, thứ tự ID, mẫu ngoài khoảng và độ bao phủ theo loài. Sai số tuyệt đối cho phép giữa Python và JavaScript là `1e-6 g`. Lượt kiểm Chromium bao gồm biểu mẫu, đổi mô hình, đổi mức bao phủ, CSV, offline sau khi tải và phiên độc lập. Nếu máy chủ HTTP thử nghiệm gặp lỗi kết nối dưới 10 lượt đồng thời, phục vụ cùng `dist/` bằng máy chủ HTTP có hàng đợi kết nối lớn hơn. [Bộ kiểm số](../tests/static_parity.mjs) · [Bộ kiểm trình duyệt](../tests/browser_static.py)

## Giao diện Voilà và cấu hình Render

Voilà chạy notebook rút gọn ở localhost qua `python -m source.present`. Render chạy `python -m source.presentation_cache` ở bước build để lưu hai bộ predictor và biểu đồ mở đầu. Launcher kiểm hash của cache, số liệu so sánh và thí nghiệm trước khi mở phiên cloud. Cấu hình đọc `PORT`, dùng `/healthz`, giới hạn hai kernel đang hoạt động và hủy kernel khi không hoạt động. Sau khi mất kết nối, giao diện đối chiếu giá trị đã được kernel ghi nhận trước khi cho tính lại. [Blueprint](../render.yaml) · [Launcher](../source/present.py) · [Server](../source/presentation_server.py) · [Màn hình kết nối lại](figures/wildlife/reconnect.webp)

Để thử cloud mode cục bộ, chạy `python -m source.presentation_cache`, sau đó `python -m source.present --cloud`. Cổng mặc định là 10000. Dùng `tests/browser_deployment.py` và `tests/browser_recovery.py` để kiểm đường mở phiên và phục hồi lựa chọn. Ứng dụng chính thức ở [Vercel](https://palmer-penguins-lab01.vercel.app/) và bản dự phòng ở [Render](https://palmer-penguins-lab01.onrender.com/). Các URL đó có thể chạy SHA khác checkout hiện tại.

## Phiên bản đã triển khai trước đợt rà soát

Bản Vercel đo ngày 30/11/2026 dùng SHA `10bcc5305acd7103168e04483bed4a1a67f0e00f`. Bản Render dùng SHA `3122566ac0eca18d23f35b23aa7d8112e8244fc3`. Chromium ở mốc đó ghi trung vị thời gian sẵn sàng của biểu mẫu 2,28 giây trên Vercel và 21,40 giây trên Render (desktop, năm lượt cho mỗi dịch vụ). Số đo phản ánh cấu hình và mạng tại thời điểm thử. [Biên bản và số liệu gốc theo SHA](https://github.com/phuctran33/regression-lab01/blob/53442f8f448f53857ad00b6a3bc020ea0c4f7774/report/static-deployment.md) · [Cấu hình Render khi triển khai](https://github.com/phuctran33/regression-lab01/blob/53442f8f448f53857ad00b6a3bc020ea0c4f7774/report/render-deployment.md)
