# Nghiệm thu triển lãm Palmer Penguins

Bảng dưới ghi lại lần nghiệm thu bản Natural History Exhibit tại `edc17b1`. [Ảnh, số liệu và giới hạn của bản điện ảnh](cinematic-design.md)

**Điểm tự đánh giá theo 21 tiêu chí là 97/100.** Bản đối chứng là `main` ở `687e9cc`, đã có OLS và M1–M4. Điểm 82/100 là mốc review người dùng cung cấp. Bảng 19 khía cạnh ở dưới chấm lại ảnh và hành vi của cả hai bản. Giảng viên quyết định điểm chính thức. [Dữ liệu nghiệm thu][qa] · [Kịch bản hai phút][demo]

## Ảnh từ ứng dụng thật

| Màn | Đối chứng | Bản triển lãm |
| --- | --- | --- |
| Laptop 1366 × 768 | [Màn hình đầu][old-laptop] | [Mẫu vật, năm đầu vào, dự đoán và khoảng trong cùng màn hình][laptop] |
| Điện thoại 390 × 844 | [Màn hình đầu][old-phone] | [Bộ chọn cá thể và nút dự đoán][phone] |
| Dự đoán cá thể | Biểu mẫu bắt đầu sau phần kết quả trên điện thoại | [Adélie](figures/application/species-adelie.webp) · [Chinstrap](figures/application/species-chinstrap.webp) · [Gentoo](figures/application/species-gentoo.webp) |
| So sánh mô hình | Chuyển mô hình có thể làm mất hình ΔMAE | [Năm khoảng cùng trục gram](figures/application/intervals.png) · [Forest plot và bảng năm mô hình][bench] |
| Kiểm chứng khoảng | Có sẵn 69 ID test | [ID 119 nằm dưới cận dưới][id] · [Bao phủ và độ rộng](figures/application/coverage-width.png) |
| Phương pháp | Công thức và dữ liệu hiệu chỉnh có sẵn | [218 huấn luyện → 55 hiệu chỉnh → 69 kiểm tra][method] |

Các ảnh màn hình đầu giữ đúng chiều cao cửa sổ và vị trí mở trang. Trong Voilà ở 1366 × 768, bộ chọn mẫu bắt đầu ở y = 191 px, hình chim ở 200 px, khối lượng ở 551 px và nút **Dự đoán** ở 636 px. Tại 390 × 844, bộ chọn mẫu dịch từ y = 964 px lên 247 px. Người dùng có thể chạm hình chim nhỏ để mở sơ đồ hoặc bấm dự đoán để chuyển tiêu điểm tới kết quả. Bảng rộng cuộn riêng trong vùng có tên truy cập. [Các tọa độ đo trực tiếp][qa]

Các khổ còn lại có ảnh riêng. [1920 × 1080](figures/application/viewport-1920.png) · [1440 × 900](figures/application/viewport-1440.png) · [1280 × 720](figures/application/viewport-1280.png) · [768 × 900](figures/application/viewport-768.png) · [430 × 844](figures/application/viewport-430.png) · [320 × 720](figures/application/viewport-320.png)

Ảnh lưu trữ ở mốc `7497080` thuộc giai đoạn bốn mô hình. Hai ảnh đối chứng ở đầu bảng thuộc phiên bản năm mô hình `687e9cc`. [Ảnh lịch sử](figures/prediction-before.png)

## Lỗi tái hiện và kết quả sửa

| Tình huống đã thử | Kết quả trên bản triển lãm |
| --- | --- |
| Trên Chromium 156/Linux, gõ `44,7` vào chiều dài mỏ của bản đối chứng thu được `447`. Chromium 159/macOS ở locale en-US và vi-VN đã chấp nhận dấu phẩy trong cùng ô cũ. | Gõ hoặc dán `44,7` và `44.7` đều truyền 44.7 cho predictor. CSV thực tải về cho OLS 3.574,181442 g và hai cận 2.937,891890–4.210,470994 g. Ô lỗi giữ nguyên chuỗi cho người dùng sửa. [Kiểm thử nhập và tải tệp][browser] |
| Ở Benchmark, chuyển mô hình đang chọn làm biểu đồ ΔMAE trống đến lần bấm dự đoán tiếp theo. | Biểu đồ và bảng test vẫn hiện khi đổi mô hình, sửa số đo hoặc nhập sai. CSV của cá thể cũ được gỡ. Khi cần split conformal, có thể chuyển chế độ ngay ở tab đang đọc. [Bảng năm mô hình][bench] · [Đối chiếu predictor][numeric] |
| Mở điện thoại phải cuộn qua kết quả mới tới lựa chọn mẫu. Chọn mẫu liên tiếp hoặc bấm dự đoán ngay sau sửa số cần đồng bộ biểu mẫu, hình và CSV. | Luồng mới bắt đầu ở mẫu, giữ kết quả ngay sau nút. Phiên bản kết quả trong kernel chặn lần vẽ cũ ghi đè. Chỉ lần bấm dự đoán thành công mới chuyển focus trên màn hình hẹp. [Ảnh điện thoại][phone] · [Bài thử đổi nhanh][browser] |
| Vòng xem ảnh phát hiện cận mỏ quá sát, ảnh chim nhỏ có thể trống khi widget được gắn trước tiêu đề, còn thanh tab bị tràn trong ô notebook hẹp. | Kính dùng đúng bản vẽ của loài, thấy mắt và chân mỏ. Bài trình duyệt kiểm ảnh nhỏ đã giải mã và chạm được. Thanh tab tự ngắt dòng cả khi JupyterLab dành một phần chiều rộng cho thanh công cụ. [Bản vẽ và ba bố cục][art] · [Ảnh khổ nhỏ](figures/application/viewport-320.png) |

## Kiểm thử, trợ năng và dữ liệu khoa học

- Python 3.12.15, JupyterLab 4.5.6 và Voilà 0.5.13. Bộ kiểm thử có **40/40 unit test đạt**. Lệnh `python -m source.check_week2 --notebook` đạt **14/14 mục**, gồm chạy notebook từ kernel mới và kiểm các widget của cả năm mô hình. [Kết quả chi tiết][qa]
- OLS mặc định là 3.571,7 g, khoảng dự đoán 95% là 2.935,5–4.208,0 g, có 67/69 cá thể test trong khoảng. M2 có 62/69 ở 90% và 68/69 ở 95%. Với M2 ở 90%, ID 119 nặng 3.325,0 g, dự đoán 3.953,4 g, khoảng 3.445,3–4.461,5 g. Cả bốn CI bootstrap của ΔMAE so với OLS đều chứa 0. [Kiểm chứng đến ID][id] · [Bảng Benchmark][bench]
- Chạy lại `python -m source.analysis.comparison --output /tmp/palmer-comparison.json` và so từng byte với `report/comparison.json`. Hai tệp có cùng SHA-256 `f9bab94b4e82e0cd6a1149ff7c83f42ad6387774b225745efa5830de974cd503`. [Dữ liệu thống kê](comparison.json)
- Bài trình duyệt đi qua bốn màn, năm mô hình, hai mức 90%/95%, preset, CSV, ô sai, đổi nhanh, quay lại sửa, ghim điểm, phóng hình và reset từ chế độ phân tích. Voilà chạy với yêu cầu HTTP ngoài localhost bị chặn. Các phép thử dùng nhiều engine, ô nhập và danh sách chọn gốc, chuột, bàn phím cùng sự kiện chạm mô phỏng. [Các lượt chạy và 12 trạng thái axe trên từng engine][qa]
- Axe-core 4.14.1 kiểm các thẻ WCAG 2 A/AA, 2.1 A/AA và 2.2 AA trong vùng ứng dụng. Những mục `color-contrast` cần người đánh giá gồm chữ trên cảnh nền, chú thích SVG, dải kết quả và select hệ thống. Đã đọc chữ trên ảnh thật và đo nền tại vị trí glyph khi ẩn chữ. 63 mẫu trên chữ và nền ở 1366 px và 390 px đạt từ 5,17:1. JSON lưu từng kết quả. Đã thử giảm chuyển động, màu hệ thống, bàn phím, focus của dialog, Escape và zoom gốc 200% bằng API zoom tab của Chromium. [Kết quả đo][qa]
- Orca với Chromium 156 trên Linux phát tên ứng dụng, thông báo đang tính, kết quả OLS 3.574,2 g và cả hai cận sau khi nhập 44,7. Trình đọc phát tên điều khiển chọn điểm, nội dung điểm xu hướng và nút mở rộng. Sau Escape, tiêu điểm về **Mở rộng biểu đồ**. Phiên này dùng bộ tổng hợp giọng và thiết bị âm thanh ảo. VoiceOver, NVDA, điện thoại thật, máy chiếu phòng học và đánh giá độc lập của người mới còn chờ xác minh. [Trích log Orca][qa]

## Hiệu năng cục bộ

Đo trên cùng máy, trình duyệt Chromium 159, Voilà ở 1366 × 768, một luồng BLAS và chặn truy cập HTTP bên ngoài. Mỗi bản chạy ba phiên trình duyệt và kernel mới. Ba mốc dừng là khi số khối lượng mặc định xuất hiện, khi số mới hiện sau lần bấm dự đoán và khi hình kiểm chứng có mô tả 67/69. Bảng dùng trung vị. [Ba lượt gốc cho mỗi bản][qa] · [Mã đo](../tests/benchmark_prediction.py)

| Thao tác | Main đối chứng | Triển lãm |
| --- | ---: | ---: |
| Mở tới kết quả đầu | 16,307 s | 14,122 s |
| Dự đoán lại | 230 ms | 225 ms |
| Chuyển đến hình kiểm chứng | 221 ms | 226 ms |

Trong lần so cặp này, kết quả đầu tiên xuất hiện sớm hơn 2,185 s theo trung vị. Hai thao tác tiếp theo chênh 5 ms theo hai hướng và các khoảng thời gian đo được chồng lấp. Mỗi phiên tự fit mô hình và hiệu chỉnh khoảng. Lượt đo riêng trong Python mất 8,259 s cho M3 trên proper train và 1,821 s cho M4, so với 0,105 s để tạo kết quả đầu tiên sau khởi tạo. Ba WebP mẫu vật dùng tổng cộng 337.436 byte. Ảnh màn hình chờ thêm 3.644 byte. Trình duyệt dùng lại cùng một ảnh cho toàn thân và kính phóng đại. Ba lượt cho thấy chi phí demo trên máy đã đo. [Màn hình khi chờ](figures/application/loading.png) · [Số liệu gốc][qa]

## 21 tiêu chí nghiệm thu theo trọng số

| Nhóm và tiêu chí | Đạt | Tối đa | Bằng chứng và lý do còn mất điểm |
| --- | ---: | ---: | --- |
| Thị giác · Nhận diện và minh họa phục vụ nhập liệu | 3,75 | 4 | Ba hình và ba bộ mốc giải phẫu riêng. Chưa có chuyên gia điểu học duyệt mốc gần gốc mỏ trên bản vẽ. [Ba mẫu vật][art] |
| Thị giác · Phân cấp thao tác và số chính | 5 | 5 | Một nút chính, khối lượng và hai cận cùng dải, metric phụ ở dưới. [Laptop][laptop] |
| Thị giác · Font và độ đọc của biểu đồ | 3,75 | 4 | Bản compact có nhãn trục riêng. Dấu trong hình 69 điểm vẫn dày ở 320 px. [Hình kiểm chứng][id] |
| Thị giác · Bố cục laptop và màn chiếu | 4,5 | 5 | Đã đo bốn khổ desktop. Chưa có số đo khoảng nhìn hoặc ánh sáng từ máy chiếu thật. [Màn hình đầu][laptop] |
| Thị giác · Nhất quán bốn màn | 2 | 2 | Cùng kiểu chữ, màu mô hình, điều khiển và inspector. [So sánh][bench] · [Phương pháp][method] |
| Trải nghiệm · Người mới bắt đầu được | 4,5 | 5 | Mẫu đứng đầu trang ở 390 px. Chưa có buổi thử với người mới độc lập. [Điện thoại][phone] |
| Trải nghiệm · Năm đầu vào và thập phân | 5 | 5 | Thử cả gõ và dán vào predictor, đọc lại CSV và thử giá trị lỗi. [Kịch bản kiểm][browser] |
| Trải nghiệm · Nút dự đoán và phản hồi | 5 | 5 | Có trạng thái đang tính, số đã tính, focus sau bấm và hai cận. [Giao diện][laptop] · [Log][qa] |
| Trải nghiệm · Điều hướng và ngữ cảnh | 5 | 5 | Có lối đổi chế độ tại chỗ. Bảng năm mô hình còn xem được sau thay cấu hình. [Kiểm thử][browser] |
| Trải nghiệm · Báo lỗi, reset và dữ liệu cũ | 5 | 5 | Ô báo lỗi giữ nguyên chuỗi đang nhập, xóa CSV cũ và đặt lại cả sơ đồ lẫn ghim điểm. [Báo lỗi](figures/application/input-error.png) · [Kiểm thử][numeric] |
| Khoa học · Năm mô hình từ nhập đến biểu đồ | 5 | 5 | Cả năm predictor fit, dự đoán cá thể và có kết quả theo protocol. [Đối chiếu][qa] |
| Khoa học · Khoảng, mục tiêu và tỷ lệ test | 5 | 5 | Dải OLS có cả mức 95%, 67/69 và hai cận theo gram. [Ảnh OLS][laptop] |
| Khoa học · ΔMAE, CI và chỉ số | 5 | 5 | Có đủ năm dòng và bốn CI ghép cặp, đường tham chiếu bằng 0. [Forest plot][bench] |
| Khoa học · Kiểm chứng đúng ID và hai cận | 5 | 5 | ID 119 có số thực, dự đoán, giới hạn và ký hiệu ngoài khoảng. [ID 119][id] |
| Khoa học · Hình, bảng và kết luận | 4,75 | 5 | Mỗi hình có câu đọc nhanh và bảng. Bảng benchmark bảy cột vẫn cần cuộn ngang cục bộ ở khổ nhỏ. [Bảng][bench] |
| Tiếp cận · Mobile vào được ngay | 4,75 | 5 | Đã thử tám khổ và chạm mô phỏng. Chưa thử phần cứng điện thoại. [Điện thoại][phone] · [Log][qa] |
| Tiếp cận · Phím, focus và zoom | 5 | 5 | Chọn phép đo, nhập, trả focus từ hộp thoại, dự đoán và kiểm ID ở zoom gốc 200%. [Log][qa] |
| Tiếp cận · Nhãn, tương phản và thông báo | 4,5 | 5 | Có axe, lấy mẫu tương phản và đầu ra giọng Orca. VoiceOver và NVDA chưa được kiểm trực tiếp. [Log][qa] |
| Trình diễn · Notebook, Voilà và ngoại tuyến | 5 | 5 | Hai entry point cùng widget và predictor. Standalone chạy với lưu lượng ngoài máy bị chặn. [Kịch bản][demo] · [Log][qa] |
| Trình diễn · Chờ và hiệu năng | 4,5 | 5 | Có ảnh và trạng thái lúc fit. Khởi tạo cả năm predictor vẫn mất nhiều giây trên máy đo. [Hiệu năng][qa] |
| Trình diễn · Đồng bộ bàn giao | 5 | 5 | README, PDF, §3.4, ảnh chụp và demo đều dùng OLS cùng M1–M4. [Báo cáo tích hợp](integration.pdf) · [Demo][demo] |
| **Tổng** | **97** | **100** | Thị giác 19/20, trải nghiệm 24,5/25, khoa học 24,75/25, tiếp cận 14,25/15, trình diễn 14,5/15. |

## 19 khía cạnh thiết kế trước và sau

Mỗi cột điểm là tự đánh giá trên thang 100. Trung bình cộng dành riêng cho bảng này. Các điểm hình thức phản ánh việc xem ảnh ở kích thước thật, ảnh thu nhỏ và thử ba thao tác chọn mẫu, sửa phép đo và tìm ID ngoài khoảng. Mức 95–99 ghi nhận phần thể hiện tốt trong phạm vi có bằng chứng.

| Khía cạnh | Main | Triển lãm | Đối chiếu |
| --- | ---: | ---: | --- |
| Thẩm mỹ tổng thể | 82 | 95 | Hình mẫu vật thành điểm nhìn chính, nền kết quả có độ tương phản riêng. [Trước][old-laptop] · [Sau][laptop] |
| Định hướng mỹ thuật | 80 | 97 | Một hệ trưng bày đi từ mẫu vật đến quan sát có thể kiểm chứng. [Bảng tham chiếu][art] |
| Tính riêng | 80 | 94 | Bốn phương án minh họa, ba ảnh loài được chọn. [Tranh và quy trình][art] |
| Ấn tượng lần đầu | 78 | 95 | Hình chim, phép đo và khối lượng mặc định xuất hiện cùng lúc. [Trước][old-laptop] · [Sau][laptop] |
| Chất lượng hero | 71 | 96 | Tranh riêng theo loài và cận cảnh lấy từ cùng nguồn. [Các loài][art] |
| Độ đúng minh họa khoa học | 78 | 94 | Đối chiếu đặc điểm loài và sơ đồ đo của nhóm dữ liệu, còn thiếu thẩm định chuyên gia. [Nguồn giải phẫu][art] |
| Bố cục | 76 | 96 | Ba phương án render thật, lựa chọn dựa trên luồng đọc và vị trí thao tác. [Các prototype][art] |
| Typography | 86 | 95 | Tên khoa học nghiêng, khối lượng và đơn vị hai cỡ, chữ số bảng thẳng cột. [Màn hình][laptop] |
| Thứ bậc thị giác | 75 | 97 | Năm input, một lần bấm, khối lượng và khoảng trên một dải. [Màn hình][laptop] |
| Hòa sắc | 85 | 96 | Nền sáng giữ tách biệt lưng tối và bụng trắng của ba loài. [Mẫu vật][art] |
| Thiết kế tương tác | 82 | 96 | Ô và sơ đồ đồng bộ hai chiều, ghim hoặc bỏ ghim đúng ID. [Kiểm thử][browser] |
| Trực quan hóa khoa học | 88 | 97 | Khoảng, ΔMAE và các điểm ngoài khoảng có trục, đơn vị, ký hiệu và bảng tương ứng. [Benchmark][bench] · [ID 119][id] |
| Khả dụng | 77 | 96 | Mẫu ở đầu mobile, xử lý dấu phẩy và giữ bằng chứng test khi sửa cá thể. [Trước][old-phone] · [Sau][phone] |
| Khả năng tiếp cận | 85 | 94 | Đo tương phản, thử Orca, phím và zoom. Còn giới hạn thiết bị và trình đọc khác. [Số liệu][qa] |
| Hiển thị đáp ứng | 73 | 96 | Tám viewport, hai kích thước hình, phiên notebook có thanh công cụ. [Tọa độ][qa] |
| Hiệu năng | 90 | 91 | Thời gian khởi tạo vẫn phụ thuộc fit. Trung vị và độ phân tán báo riêng cho ba thao tác. [Các lượt đo][qa] |
| Đầy đủ chức năng | 90 | 99 | Sửa trường sai, đổi predictor và xuất đúng kết quả trong cả hai entry point. [Bài kiểm][browser] |
| Chất lượng trình diễn | 80 | 97 | Standalone có nhận diện lúc chờ, toàn màn hình và kịch bản hai phút. [Demo][demo] |
| Phù hợp Lab 01 | 91 | 98 | Bao phủ mục tiêu, coverage thực nghiệm, khoảng cá thể và CI bootstrap đều truy được về dữ liệu. [Bảng số](comparison.json) |
| **Trung bình** | **81,4** | **95,7** | Các trọng số chấm nhiệm vụ nằm ở bảng 21 tiêu chí phía trên. |

## Tái chạy

Sau khi cài môi trường theo README, chạy các lệnh dưới đây từ thư mục repository. Các bài Playwright cần browser binary, Playwright Python và bản axe-core cục bộ. URL JupyterLab dùng một bản sao notebook có bật `--expose-app-in-browser`. Các dependency kiểm thử trình duyệt nằm trong môi trường QA riêng. [README](../README.md) · [Skill và công cụ thực sự dùng][art]

```bash
python -m unittest discover -s tests -v
python -m source.check_week2 --notebook
python -m source.present
python tests/browser_prediction.py http://127.0.0.1:8866 --presentation --touch --axe /path/to/axe.min.js
python tests/browser_prediction.py "<URL notebook bản sao>" --browser firefox --axe /path/to/axe.min.js
python tests/benchmark_prediction.py http://127.0.0.1:8866 --presentation
```

[qa]: ui-checks.json
[demo]: section-3-4-application.md#demo-hai-phút
[art]: exhibit-design.md
[laptop]: figures/application/viewport-1366.png
[phone]: figures/application/viewport-390.png
[old-laptop]: figures/application/before-1366.png
[old-phone]: figures/application/before-390.png
[id]: figures/application/outside.png
[bench]: figures/application/benchmark-five.png
[method]: figures/application/method.png
[browser]: ../tests/browser_prediction.py
[numeric]: ../tests/test_prediction_evidence.py
