# Triển khai tĩnh Palmer Penguins Lab01

Bản công khai chạy trên Vercel Hobby. Chromium ẩn danh đã dự đoán, kiểm chứng khoảng, tải CSV và mở mười phiên trình duyệt song song tại URL chính. Kết quả dưới đây dùng bản phát hành ngày 30/11/2026. [Ứng dụng](https://palmer-penguins-lab01.vercel.app/) · [Manifest công khai](https://palmer-penguins-lab01.vercel.app/manifest.json)

| Phiên bản | Git SHA | Dịch vụ |
| --- | --- | --- |
| `main` lúc bắt đầu | `cdd800a0829f63112d350e6209eac07a1e6767cb` | Khác bản Render đang chạy hai dòng badge trong README |
| Baseline đang chạy | `3122566ac0eca18d23f35b23aa7d8112e8244fc3` | Render Free Singapore, deploy `dep-dc6lvggu01pc73cq8t7g`, PR [#22](https://github.com/phuctran33/regression-lab01/pull/22) đã merge |
| Bản web tĩnh đã triển khai | `10bcc5305acd7103168e04483bed4a1a67f0e00f` | Vercel `dpl_BLtD3zkFXQBW4FTkqTdJZTEDWSn6`, release `00ea54c62a3fa768043e43ba` |

SHA-256 mô hình là `a7deaa84a3735e08ba8f1c5f50fd4bfba043a11ce099ca99308a007474726551`. SHA-256 số liệu kiểm chứng là `7176e4ef89e41d58d39dd2210c0648dd4af757821778417adb894c96dbcf82e3`. Manifest công bố schema, các phiên bản thư viện, thứ tự biến, ID và SHA-256 của bốn tập, dữ liệu và 26 tệp. Bản phát hành được dựng lại từ checkout sạch trên cùng Python 3.12.15/arm64 và đối chiếu từng byte. [Triển khai Vercel](https://vercel.com/court-mate/palmer-penguins-lab01/BLtD3zkFXQBW4FTkqTdJZTEDWSn6)

## Kiến trúc và chi phí

Python xuất estimator đã fit và số liệu test trước khi phát hành. Trình duyệt dùng JavaScript double để tính đầu vào mới, khoảng và các đường xu hướng có điều kiện. Chart SVG có chọn điểm, tooltip, ghim, bàn phím, phóng to, bảng và ID. Mô hình, số liệu và mã cùng nằm dưới URL chứa hash. HTML và manifest đầu trang yêu cầu xác nhận lại cache. CSS, ảnh và phông chữ có cache immutable một năm. Tổng `dist/` 1.354.608 byte. Mô hình chiếm 77.189 byte và số liệu kiểm chứng chiếm 48.289 byte trước nén. Ảnh Adélie mở đầu được tải ưu tiên. Ảnh toàn cảnh của Gentoo và Chinstrap tải khi chọn loài. Phông thu gọn giữ các ký tự tiếng Việt và ghi giấy phép tại chân trang.

Vercel CLI xác nhận workspace `court-mate` ở gói Hobby. Dự án Lab01 mới nhận riêng tệp dựng sẵn qua CLI và dùng subdomain miễn phí. Đây là demo học tập dùng tệp tĩnh, không có Function, lưu trữ trả phí, thẻ mới hay trial. Mức sử dụng chia sẻ của Hobby gồm 100 GB Fast Data Transfer, 10 GB Fast Origin Transfer và 1 triệu CDN request trong kỳ áp dụng. Khi vượt hạn mức, tính năng có thể bị tạm dừng theo chính sách Hobby. Chi phí phát sinh cho cấu hình này là 0 USD. [Gói Vercel Hobby](https://vercel.com/docs/plans/hobby) · [Giới hạn Vercel](https://vercel.com/docs/limits)

- Render Static Sites dùng quota băng thông và phút build chung. Với workspace có phương thức thanh toán, vượt quota có thể phát sinh tiền. Gói Free Web còn có sleep và 750 giờ dùng chung mỗi workspace. Phiên CLI Render xác nhận service gói Free, còn thông tin thanh toán workspace chưa xác minh được. [Render Free](https://render.com/docs/free) · [Hóa đơn Render](https://render.com/docs/faq) · [Render Static Sites](https://render.com/docs/static-sites)
- Cloudflare Pages cho phép request tài nguyên tĩnh miễn phí không giới hạn. Request qua Functions dùng quota Workers. Máy làm việc chưa có phiên Cloudflare để Direct Upload. GitHub Pages hỗ trợ repo public miễn phí, nhưng tài khoản làm việc có quyền push và thiếu quyền Admin để bật Pages ở repo gốc. [Cloudflare Pages](https://developers.cloudflare.com/pages/functions/pricing/) · [Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) · [Giới hạn GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)
- Vercel Functions hiện hỗ trợ WebSocket. Kết nối bị giới hạn bởi thời lượng Function và phiên kết nối lại có thể vào instance khác. Hugging Face yêu cầu gói trả phí khi tạo Space Gradio hoặc Docker dùng CPU Basic. [WebSocket trên Vercel](https://vercel.com/kb/guide/do-vercel-serverless-functions-support-websocket-connections) · [Hugging Face Spaces](https://huggingface.co/docs/hub/spaces-overview)

## Đối chiếu mô hình và khoảng

Chạy 175.410 phép so với Python trên máy local và trên module thực tế tải từ URL công khai. Bộ 4.480 dòng gồm 69 test, 273 train, năm preset, sáu cặp loài–giới tính, 2.400 đầu vào seeded, tám trường hợp thiếu hoặc ngoài tập category và 1.719 điểm ở/giáp/ngoài knot hoặc endpoint. Ngưỡng tuyệt đối `1e-6 g`, `rtol=0`.

| Phần đối chiếu | Max absolute error (g) |
| --- | ---: |
| Dự đoán Benchmark OLS, M1, M2, M3, M4 | 2,73 × 10⁻¹² |
| Dự đoán Conformal OLS, M1, M2, M3, M4 | 3,64 × 10⁻¹² |
| Hai cận Conformal 90% và 95% | 3,64 × 10⁻¹² |
| OLS Benchmark CI trung bình và PI cá thể 95% | 1,82 × 10⁻¹² |

Benchmark học trên 273 dòng và Conformal học trên 218 dòng. Mỗi chế độ dùng đúng imputer, encoder, scaler hoặc spline và estimator đã fit của mình. M3 dùng λ=100 ở Benchmark và λ=10 ở Conformal, nối tiếp tuyến tại biên. M2 dùng spline với ngoại suy hằng. M1 đọc alpha từ estimator tốt nhất của từng lần fit. Giá trị thiếu trong JSON dùng null để áp dụng imputer. Category lạ đi theo handle_unknown="ignore". 55 residual hiệu chỉnh khớp với Python, hạng conformal là 51 và 54. Thứ tự 69 ID test, ID ngoài khoảng, số đếm theo loài và các trường CSV đã đối chiếu. M1–M4 Benchmark xuất dự đoán điểm. `report/comparison.json` giữ SHA-256 `f9bab94b4e82e0cd6a1149ff7c83f42ad6387774b225745efa5830de974cd503`. [Số liệu thô và sai số của từng mô hình](static-deployment-checks.json)

## Hiệu năng trên URL công khai

Chromium 159.0.8154.6 headless trên MacBookPro17,1, macOS 14.6.1, Wi-Fi `en0`. Desktop 1366×768 dùng mạng thực tại thời điểm đo. Mobile giả lập 390×844, DPR 2, 150 ms, tải xuống 1,6 Mbps, tải lên 0,75 Mbps và CPU chậm 4×. Mỗi ô dưới đây dùng 5 context mới mỗi bản/mỗi profile cho lượt mở và 30 lượt đổi số đo cánh bơi rồi dự đoán mỗi bản/mỗi profile. Context mới dùng cache trình duyệt mới, CDN và Render có thể đã ấm. CSV và chart mới được ghi thời điểm riêng. P95 thực nghiệm lấy hạng gần nhất và có ít mẫu.

| Mốc đo | Desktop Render → Vercel | Mobile Render → Vercel |
| --- | ---: | ---: |
| TTFB điều hướng, trung vị | 1.918 → 98 ms | 1.850 → 218 ms |
| Form sẵn sàng, trung vị | 21,40 → 2,28 s | 100,62 → 2,68 s |
| Dự đoán đầu/CSV, trung vị | 21,35 → 2,28 s | 100,10 → 2,68 s |
| Chart đầu, trung vị | 21,60 → 2,30 s | 101,17 → 2,75 s |
| Tương tác dự đoán/CSV, trung vị / p95 | 284 / 506 → 0,7 / 1,0 ms | 445 / 676 → 6,5 / 7,9 ms |
| Tương tác chart, trung vị / p95 | 2.040 / 2.834 → 18 / 55 ms | 3.402 / 3.976 → 32 / 96 ms |
| LCP, trung vị | 21,54 → 2,34 s | 101,20 → 2,81 s |
| HTTP transfer tới chart đầu, trung vị | 1.534 → 543 kB | 1.534 → 220 kB |

Lượt đánh thức Render riêng bắt đầu 21:48:20, hơn 15 phút sau khi đóng phiên trước. Log xác nhận tiến trình cũ dừng lúc 21:48:03 và Voilà lắng nghe trở lại lúc 21:48:52. GET /healthz đạt HTTP 200 sau **37,54 giây**, gồm kết nối mạng và thời gian chờ host. Lượt trình duyệt ngay sau đó cần thêm **41,87 giây** tới CSV và **42,14 giây** tới chart. Lượt này nhận 4.758.406 byte payload WebSocket qua 14 frame trước chart đầu. Bản tĩnh được phục vụ từ CDN với TTFB ở bảng trên, không có tiến trình ứng dụng cần đánh thức.

Số byte là Resource Timing của HTTP, gồm header theo cách Chromium báo cáo. Số này chưa gồm WebSocket của baseline và có thể chụp trước khi ảnh hero hoàn tất trên mobile. Tổng layout shift chưa có tương tác người dùng có trung vị 0,083 → 0,023 trên desktop và 1,219 → 0 trên mobile. Event Timing ghi sự kiện dài nhất mà trình duyệt báo trong lượt thử. Trung vị desktop là 56 → 64 ms, mobile là 40 → 136 ms. Đây là các phép đo ngắn trong Chromium giả lập, chưa có INP thực địa. Các số ở tài liệu Render cũ là số lịch sử. [Raw timings](static-deployment-checks.json) · [Tài liệu Render trước đây](render-performance.md)

## Chức năng và phiên

- Chạy bốn mục Dự đoán cá thể, So sánh mô hình, Kiểm chứng khoảng và Phương pháp. Kiểm cả năm mô hình, hai giao thức, 90%/95%, kiểm tra điểm và bảng, tải CSV có BOM UTF-8, phông tiếng Việt và ghi công ảnh.
- Kiểm 44,7 và 44.7, Enter từ ô đo, chuỗi sửa số đo rồi đổi model/chế độ và Dự đoán ngay, giá trị rỗng, sai kiểu, sai bước và ngoài phạm vi. Cảnh báo Gentoo 197 mm dùng biên 203–230 mm trên 74 Gentoo trong proper train và 203–231 mm trên 100 Gentoo trong Benchmark.
- Mobile 390×844, thao tác chạm thước và chart, điều khiển điểm bằng phím, ghim, thoát hộp thoại và trả tiêu điểm. Kiểm zoom CSS 200%, reduced motion và nội dung vùng thông báo `aria-live`. Axe 4.14.1 báo 0 vi phạm tự động ở bốn trạng thái và đánh dấu tương phản trên ảnh cần xem thủ công. VoiceOver và trình duyệt Safari chưa chạy.
- Sau khi đã tải, ngắt mạng và tính dự đoán, hiển thị biểu đồ, chuyển mục kiểm chứng. Lần mở mới cần mạng. Ảnh loài tải theo lựa chọn nên ảnh chưa tải cũng cần mạng. Chạy 5 rồi 10 context độc lập, mỗi context nhận đúng số đo và dự đoán của mình. Tab thử tiếp tục dự đoán sau 330,5 giây không thao tác.

## Bản Voilà dự phòng

Render vẫn chạy commit `3122566`. Mức tối đa hai phiên được giữ vì RAM ở gần giới hạn. Log trong lượt đo ghi một phiên dùng khoảng 453–496 MiB lúc mở xong, với đỉnh cgroup khoảng 512 MiB trên giới hạn cấu hình 512 MiB. Kiểm hai phiên đang hoạt động và phản hồi HTTP 503 cho phiên thứ ba ở bản cloud chạy local để tránh tranh slot với người dùng Render.

Đo theo các tổ hợp chart của baseline trên Mac ghi `_figure_cache` 71 mục, 5.851.170 byte PNG và metadata tuần tự hóa. `_recent_trends` có đúng 6 mục, 1.074.593 byte. Đỉnh RSS tăng từ 182.157.312 lên 229.720.064 byte trong lần quét. RSS gồm Python/Matplotlib và bộ cấp phát. Phép đo này chưa đủ kết luận rò bộ nhớ.

Bản mã dự phòng trong nhánh trả 404 cho kernel lạ, sai cookie hoặc đã cull bằng phản hồi trực tiếp giữ nguyên kiểm tra ownership. Điều này tránh lỗi phụ `get_current_user` từng thấy trong log và giữ kiểm tra CSRF/origin của server. Loader ghi “Đang chuẩn bị mô hình và khoảng dự đoán”. Cache build có manifest. Cloud mode lưu số đo hợp lệ đã được kernel xác nhận theo phiên bản cache trong tab để khôi phục và tính lại khi mở kernel mới. Đã kiểm reload, tab riêng, back/forward, từ chối dữ liệu lưu sai phiên bản hoặc ngoài biên và mở lại sau 340 giây. Log local ghi cull sau 319 giây trong cả phiên còn WebSocket và phiên đã đóng tab. Chuỗi sửa số đo, đổi M2 và bấm ngay thành công ở lần đầu trong lượt local. Lỗi cần bấm lần hai của khảo sát trước chưa có nguyên nhân được xác nhận. Quét cache phát hiện 10 hình Phương pháp trùng theo lựa chọn độ rộng đã ẩn. Bản mã dự phòng bỏ lựa chọn này khỏi khóa cache của mục Phương pháp. [Bản Render hiện tại](https://palmer-penguins-lab01.onrender.com/) · [Cấu hình Render](render-deployment.md)

## Build, deploy lại và rollback

`source/static_export.py` xuất toán học. `source/static_evidence.py` lấy dự đoán test, số liệu CV/bootstrap đã đối chiếu và các bảng kiểm chứng. `source/static_build.py` dựng tệp tĩnh và manifest. `web/` chứa engine, biểu đồ và trạng thái trình duyệt. Các view thước, sơ đồ và inspector được dùng lại từ `source/ui/`. Notebook, dữ liệu, thuật toán, split và báo cáo khoa học nằm tại các đường dẫn cũ.

Để phát hành lại bản đã đo, checkout commit `10bcc5305acd7103168e04483bed4a1a67f0e00f` trong worktree sạch với Python 3.12.15 và quyền deploy dự án đã tạo. Build tĩnh offline dùng `python -m source.static_build` rồi phục vụ `dist/` tại localhost. Các lệnh sau tái dựng, kiểm numerical parity và upload tệp dựng sẵn.

```bash
python -m pip install -r requirements.txt -r web/build-requirements.txt
python -m tests.static_golden /tmp/palmer-golden
node tests/static_parity.mjs /tmp/palmer-golden/models.json /tmp/palmer-golden/golden.json
python -m source.static_build --vercel
vercel deploy --prebuilt --prod --project palmer-penguins-lab01 --scope court-mate
```

Gói Hobby hỗ trợ quay lại deployment production ngay trước đó. Có thể phục hồi bản đã kiểm bằng `vercel rollback dpl_BLtD3zkFXQBW4FTkqTdJZTEDWSn6 --scope court-mate` khi đây là release production ngay trước đó. Nếu cần bản cũ hơn, dựng lại từ Git SHA ở trên và kiểm manifest. Với sự cố host, dùng URL Render dự phòng trong README. Bản public đầu tiên của Vercel được giữ theo deployment ID. [Rollback Vercel](https://vercel.com/docs/cli/rollback)

Các lệnh verify trong Chromium dùng Playwright Python và tệp `axe.min.js` nếu kiểm tự động hỗ trợ tiếp cận. Đường dẫn output do người chạy chọn.

```bash
python -m pip install pytest playwright
python -m playwright install chromium
python -m pytest -q
python tests/browser_static.py https://palmer-penguins-lab01.vercel.app/ /tmp/palmer-golden/golden.json output/playwright/live --sha 10bcc5305acd7103168e04483bed4a1a67f0e00f
python tests/browser_static_performance.py https://palmer-penguins-lab01.vercel.app/ /tmp/static-timings.json --sha 10bcc5305acd7103168e04483bed4a1a67f0e00f
```

Bộ test Python ban đầu đạt 46 test và hai subtest. Sau chỉnh phần Voilà, chạy lại 19 test về khoảng dự đoán và số liệu giao diện. Đã thực thi notebook bằng kernel sạch. Giữ nguyên SHA-256 của báo cáo so sánh và tập dữ liệu.

Nhánh bàn giao là `hung/lab01-browser-inference`. Công việc phát hành web là một phần của Lab01. Các mục notebook, PDF, video và gói nộp theo README của nhóm.
