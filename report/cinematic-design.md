# Palmer Penguins · Từ chân dung đến phép đo

Bản đối chứng ở commit `3118861`. [Thiết kế và ảnh chụp hiện tại](field-plates.md)

![Cảnh mở đầu, kết quả OLS mặc định, 1366 × 768.](figures/cinematic/desktop.png)

Adélie nghiêng đầu về phía người xem. Ánh sáng sớm chạm vào viền mắt và các sợi lông còn ướt. Tên loài và khối lượng nằm bên phải, trên khoảng biển mở giữa hai lớp núi. Bấm mỏ để thấy đúng vị trí đo trên toàn thân, soi hai đầu mỏ qua kính tròn và sửa giá trị mm. Nút **Xem chân dung** đưa người xem về góc gần. Ba phím chân dung đổi loài bằng chuột, chạm hoặc bàn phím. [Trước và sau](figures/cinematic/three-versions.webp) · [Điện thoại](figures/cinematic/mobile.webp) · [Ba loài và góc đo](figures/cinematic/specimens.webp)

## Các hình đã dùng để quyết định

| Thử nghiệm | Hành vi thực sự đã dựng | Quyết định |
| --- | --- | --- |
| Gặp mẫu vật | Chạm các nhãn để đổi phép đo trên chim. | Cùng một khung hình giải thích được cả đầu vào và đầu ra, nên chọn làm luồng chính. [Bản A](figures/cinematic/prototype-a.webp) |
| Tuyến khảo sát | Chọn một trong ba trạm trên bản đồ minh họa để đổi vị trí kính soi. | Giữ cách vẽ nhánh cho sơ đồ chia dữ liệu. Một trạm địa lý giả định dễ làm người xem nhầm với vị trí lấy mẫu thật. [Bản B](figures/cinematic/prototype-b.webp) |
| Phim theo chương | Chọn khung phim để chuyển giữa nhận diện loài, phép đo và kiểm chứng. | Dùng cận cảnh lông, đường bờ và địa hình để mở từng trang phân tích. [Bản C](figures/cinematic/prototype-c.webp) |

Ba phác thảo toàn màn hình được tạo trước khi viết ứng dụng. Ba prototype HTML sau đó được render và thao tác trong Chromium. Có thể mở tệp HTML từ bản clone, với hậu tố `#a`, `#b` hoặc `#c`. Chữ và số trên phác thảo ImageGen chỉ phục vụ bố cục. [Phác thảo](figures/cinematic/concept-art.webp) · [Prototype ngoại tuyến](figures/cinematic/concepts.html) · [Bảng hình chủ đạo](figures/cinematic/moodboard.webp)

| Lần xem lại trên trình duyệt | Điều thấy trên ảnh | Thay đổi giữ lại |
| --- | --- | --- |
| 1 | Dải tối sau khối lượng cắt ngang đường chân trời. Hai số quan trọng nằm cách nhau theo chiều dọc. | Đặt khối lượng và hai cận cạnh nhau trên cùng mặt biển. Thước gram có vạch ở hai đầu khoảng và hình thoi tại dự đoán điểm. |
| 2 | Trang phương pháp cũ đưa ra liên tiếp 218, 55, 69, dễ khiến người đọc tưởng đó là một chuỗi xử lý tuần tự. | Vẽ hai lần chia tập theo đúng tỷ lệ và ghi rõ 69 cá thể test được giữ riêng. Đặt năm thao tác hiệu chỉnh cạnh hình phân vị. |
| 3 | Điện thoại dành nhiều hàng cho điều hướng. Đổi loài cần rời mẫu vật để tìm danh sách. | Rút gọn thanh điều hướng, đưa ba chân dung có tên vào tầm chạm. Giữ bộ phận đang đo sáng hơn hai đường còn lại. |
| 4 | Trong cảnh toàn thân, dãy núi chiếm nhiều diện tích và mắt chim còn nhỏ khi chiếu. | Vẽ thêm ba chân dung ngang tầm mắt, mỗi loài có mốc mỏ riêng. Một thao tác chuyển sang toàn thân có đủ hai đầu cánh. Cảnh báo đầu vào có hàng riêng để tránh che số liệu. |
| 5 | Ảnh A, B, C cho thấy góc nghiêng và ba nhãn thường trực còn khiến mắt phải chia sự chú ý. | Mở bằng chân dung nghiêng nhẹ hướng vào người xem. Đặt tên và kết quả trên vịnh phía đối diện, thu các nhãn chưa chọn về dấu vòng. |

[Ảnh trước và sau các vòng](figures/cinematic/critique.webp) · [Kính đo độ sâu mỏ](figures/cinematic/optics.webp)

## Tham chiếu thị giác

- **A · Chân dung báo của Utsubo.** Ảnh người dùng gửi đặt hai mắt sáng trong một khuôn mặt gần như chiếm trọn chiều cao. Từ đó, cảnh mở đầu được vẽ lại với chim nhìn gần chính diện, ánh ấm ở mép lông và ánh xanh hắt từ nước. Góc toàn thân ở lại cho thao tác đo.
- **B · Into the Amazon.** Trên ảnh tham chiếu, đỉnh tuyết chạm vào đường chân chữ AMAZON. Trong Lab01, tên loài in hoa nằm trong khoảng trời ngay phía trên dãy núi. Chữ nghiêng nhỏ bên dưới giữ tên khoa học dễ phân biệt. Đã xem cả trang National Geographic và các khung đồ án của Gladeye. [National Geographic](https://www.nationalgeographic.com/into-the-amazon) · [Gladeye](https://www.gladeye.com/work/into-the-amazon) · [Best Awards](https://bestawards.co.nz/digital/large-scale-websites/gladeye/into-the-amazon-national-geographic/) · [Communication Arts](https://www.commarts.com/webpicks/into-the-amazon)
- **C · Le rorqual commun.** Ảnh cá voi người dùng gửi đặt thân con vật tràn mép trái và dùng một vòng tròn nhỏ nối tới vây. Góc chân dung của Lab01 giữ một đường đo đang chọn, hai mốc còn lại có thể khám phá bằng con trỏ hoặc bàn phím. Trên điện thoại, ba nhãn luôn trong tầm chạm. Trải nghiệm *Below the Surface* được khảo sát riêng, gồm các tầng nước và thao tác *Inspect specimen*. [Below the Surface](https://below-the-surface-ocean.openai.chatgpt.site) · [Quá trình thiết kế](https://developers.openai.com/showcase/below-the-surface)
- **Vantara, Antarctica và Ōamaru.** Phim trong hồ sơ Vantara gợi cách để ánh sáng chạy dọc mép lông. Tỷ lệ cảnh bờ biển và khoảng xem mẫu vật được đối chiếu với trang nhà sản xuất Antarctica và ảnh trưng bày tại Ōamaru. Trang ARTE trả HTTP 503 lúc xem. [Clay](https://clay.global/work/vantara) · [ARTE](https://www.arte.tv/digitalproductions/en/expedition-antarctica/) · [Aster](https://www.aster-production.fr/discover-antarctica-the-exhibition/) · [Locales](https://www.locales.co.nz/projects/oamaru-penguins)
- Đã xem thêm cách các bài kể chuyện đặt chú thích bên cạnh hình, nhịp giữa các chương và hình có nhãn trực tiếp. [Sølvstrøm](https://solvstrom.com/work/national-geographic) · [The Pudding](https://pudding.cool/) · [Information is Beautiful](https://informationisbeautiful.net/) · [Awwwards](https://www.awwwards.com/) · [CSS Design Awards](https://www.cssdesignawards.com/)

## Hình, chữ và số liệu

Sáu bản minh họa chân dung và toàn thân được tạo bằng ImageGen cho Lab01. Đường sống mỏ lộ ra, đầu mỏ, độ sâu tại gốc và hai đầu cánh được đặt riêng theo tư thế của mỗi hình. Khi chạm vai ở cận cảnh, ứng dụng mở toàn thân để hiện đủ chiều dài cánh. Tỷ lệ hình mang tính minh họa. Cỡ đo lấy từ biểu mẫu hoặc hàng train được chọn. Hồ sơ dự đoán và test dùng dữ liệu Palmer Penguins. [Quy ước đo mỏ](https://allisonhorst.github.io/palmerpenguins/articles/art.html) · [Dấu hiệu nhận loài](https://www.antarctica.gov.au/site/assets/files/45511/aad-penguin-poster.pdf)

Playfair Display dành cho tên loài và khối lượng. Source Sans 3 dành cho đơn vị, chú thích và đầu vào tiếng Việt. Font, ảnh và widget được phân phối cục bộ. Hai bộ font dùng SIL OFL và được chuyển từ TTF sang WOFF2. [Nguồn Playfair](https://github.com/google/fonts/tree/5026800714d07231937d92eb4cceabf06e05d74e/ofl/playfairdisplay) · [Nguồn Source Sans 3](https://github.com/google/fonts/tree/5026800714d07231937d92eb4cceabf06e05d74e/ofl/sourcesans3) · [OFL Playfair](../source/ui/expedition/playfair-OFL.txt) · [OFL Source Sans](../source/ui/expedition/source-OFL.txt)

Frontend Design định hướng tỷ lệ hình–chữ. UI/UX Pro Max và Design System được dùng cho tiêu điểm, độ tương phản và các trạng thái nhập. ImageGen dùng cho toàn màn hình thử và minh họa loài. Playwright dùng để thao tác, xem ảnh ở kích thước thật và kiểm tra nhiều trình duyệt.

## Những màn hình để đối chiếu

| Màn hình | Ảnh từ ứng dụng |
| --- | --- |
| Dự đoán, cảnh chờ và hộp thoại | [Adélie](figures/cinematic/desktop.png) · [Chinstrap](figures/cinematic/chinstrap.webp) · [Gentoo](figures/cinematic/gentoo.webp) · [Đang fit](figures/cinematic/loading.webp) · [Báo lỗi](figures/cinematic/input-error.webp) · [Biểu đồ mở rộng](figures/cinematic/expanded.webp) |
| So sánh mô hình | [Trên laptop](figures/cinematic/compare.webp) · [Điện thoại](figures/cinematic/compare-mobile.webp) · [Năm khoảng](figures/cinematic/intervals.webp) · [Benchmark và bootstrap](figures/cinematic/benchmark.webp) |
| Kiểm chứng | [Trên laptop](figures/cinematic/verify.webp) · [Điện thoại](figures/cinematic/verify-mobile.webp) · [Ghim ID 119](figures/cinematic/outside.png) · [Bao phủ và độ rộng](figures/cinematic/coverage-width.webp) |
| Phương pháp và chẩn đoán | [Sơ đồ chia tập](figures/cinematic/method.webp) · [Điện thoại](figures/cinematic/method-mobile.webp) · [Thực tế và dự đoán](figures/cinematic/actual-predicted.webp) · [Phần dư](figures/cinematic/residual-histogram.webp) · [Sai số theo loài](figures/cinematic/prediction-errors.webp) |
| Kích thước thật | [1920](figures/cinematic/viewport-1920.webp) · [1440](figures/cinematic/viewport-1440.webp) · [1366](figures/cinematic/desktop.png) · [1280](figures/cinematic/viewport-1280.webp) · [768](figures/cinematic/viewport-768.webp) · [430](figures/cinematic/viewport-430.webp) · [390](figures/cinematic/mobile.webp) · [320](figures/cinematic/viewport-320.webp) |

## Kiểm chứng trên bản bàn giao

Chạy từ kernel mới cho kết quả **40/40 unit tests và 14/14 nhóm kiểm tra tích hợp**, gồm thực thi toàn bộ notebook. Evaluation trên cùng dữ liệu tái tạo từng byte của `report/comparison.json`. Ví dụ OLS mặc định cho 3.571,7 g, khoảng dự đoán 95% từ 2.935,5 đến 4.208,0 g. Có 67 trong 69 cá thể test nằm trong khoảng riêng của chúng. [Kết quả đối chiếu](cinematic-checks.json) · [Số liệu mô hình](comparison.json)

Chromium chạy luồng đầy đủ trong JupyterLab và Voilà. WebKit và Firefox chạy bản Voilà. Cả ba trình duyệt đã kiểm tra năm mô hình, hai mức bao phủ, Benchmark, Conformal, thay số thập phân và xuất CSV. Bản độc lập thực hiện được các thao tác khi chặn HTTP ra ngoài. axe-core hoàn tất 12 trạng thái trên Chromium và WebKit. Trên Firefox, đã kiểm từng quy tắc ở cảnh mở đầu và kiểm cả nhóm quy tắc ở trang kiểm chứng. Tệp kết quả ghi riêng những trường hợp axe yêu cầu kiểm bằng mắt. [Kết quả theo trình duyệt](cinematic-checks.json)

Đã thử bàn phím, cảm ứng mô phỏng, giảm chuyển động và zoom trình duyệt thật 200%. Trên Linux, Orca đọc thành tiếng khối lượng cùng hai cận sau khi đổi độ dài mỏ thành 44,7 mm. Đóng biểu đồ bằng Escape đưa tiêu điểm về nút mở. Trên ba loài ở hai góc quan sát và hai chiều rộng 1366/390 px, 376 phép lấy mẫu tương phản trực tiếp trên ảnh cho tỷ lệ nhỏ nhất 6,0:1 với chữ thường và 4,4:1 với chữ lớn. Máy chiếu và điện thoại vật lý vẫn cần được đánh giá trong điều kiện sử dụng thật. [Chi tiết các phép đo](cinematic-checks.json)

Ba lần mở phiên Voilà mới cho mỗi bản, chạy xen kẽ ở 1366 × 768 trên cùng máy, cho các trung vị sau. Thời gian mở bao gồm khởi động kernel, chạy notebook và chờ kết quả đầu tiên.

| Thao tác | Exhibit `edc17b1` | Bản điện ảnh |
| --- | ---: | ---: |
| Mở tới kết quả OLS đầu tiên | 16,396 s | 15,787 s |
| Đổi cánh thành 196 mm và bấm dự đoán, tính từ lúc bấm | 241 ms | 210 ms |
| Mở biểu đồ kiểm chứng, tính tới khi hiện số cá thể trong khoảng | 228 ms | 226 ms |

## Đọc ba phiên bản cạnh nhau

Điểm dưới đây do người triển khai tự đánh giá từ ảnh và hành vi thực tế. Cận cảnh giúp nhận ra từng loài nhanh hơn. Trên điện thoại, ba đường dẫn ngắn vẫn chia sẻ một diện tích hẹp và người xem phải cuộn tới nút dự đoán. [So sánh cùng kích thước](figures/cinematic/three-versions.webp)

| Tiêu chí | Tối đa | Main `687e9cc` | Exhibit `edc17b1` | Bản điện ảnh |
| --- | ---: | ---: | ---: | ---: |
| Thẩm mỹ | 20 | 10 | 14 | 17 |
| Ấn tượng trong năm giây đầu | 20 | 8 | 12 | 17 |
| Hướng mỹ thuật và nét riêng | 15 | 6 | 10 | 12 |
| Hình ảnh | 10 | 4 | 7 | 9 |
| Bố cục | 10 | 5 | 7 | 8 |
| Tương tác | 10 | 6 | 8 | 9 |
| Đồ họa khoa học | 5 | 3 | 4 | 5 |
| Khả dụng và tiếp cận | 5 | 3 | 4 | 4 |
| Phù hợp Lab01 | 5 | 5 | 5 | 5 |
| **Tổng** | **100** | **50** | **71** | **86** |

[Phép thử và số đo thực tế](cinematic-checks.json) · [Hướng dẫn chạy và kịch bản hai phút](section-3-4-application.md)
