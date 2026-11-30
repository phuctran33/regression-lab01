# Palmer Penguins · Wildlife Editorial

![Adélie trong ảnh thực địa của Christopher Michel. Bên trái là dự đoán OLS và hai cận trên cùng thước gram.](figures/wildlife/desktop.png)

Chọn đường đo trên mỏ hoặc cánh bơi để đưa tiêu điểm về ô mm tương ứng. Khi đổi từ chân dung sang toàn thân, thước giữ biến đang chọn và kính phóng đại dùng chính ảnh đó. Sau khi sửa số đo, bấm **Dự đoán** để cập nhật khối lượng, khoảng và CSV. [Điện thoại](figures/wildlife/mobile.webp) · [Góc toàn thân](figures/wildlife/body.webp) · [Chinstrap](figures/wildlife/chinstrap.webp) · [Gentoo](figures/wildlife/gentoo.webp)

## Bàn giao sau bản `db3f7de`

- Cảnh báo phạm vi nằm cùng khối lượng và khoảng dự đoán. Gentoo với cánh bơi 197 mm vẫn cho OLS 4.753,3 g và khoảng 4.117,0–5.389,6 g ở mục tiêu 95%. Cảnh báo cho biết miền quan sát 203–230 mm, có nút đưa tiêu điểm về ô Cánh bơi và đi cùng bản ghi CSV. Disclosure giữ số cá thể và cách diễn giải miền theo từng biến. [Desktop 1366 × 768](figures/wildlife/handoff/warning-desktop.webp) · [Mobile 390 × 844](figures/wildlife/handoff/warning-mobile.webp) · [Vùng kết quả sau cuộn](figures/wildlife/handoff/warning-mobile-result.webp) · [Thanh kết quả khi so sánh](figures/wildlife/handoff/warning-analysis.webp)
- Khi thử mất WebSocket sau khi kernel đã nhận 45,2 mm nhưng trước khi trình duyệt thấy xác nhận, bản `db3f7de` không xuất lại CSV sau hai thao tác tính lại và đặt lại. Bản mới đồng bộ biểu mẫu từ dữ liệu kernel xác nhận trước khi cho tính lại. Số đo đã gửi và tới kernel được giữ. Số đo dừng ở phía trình duyệt được khôi phục theo kernel, với thông báo ngay cạnh nút tính lại. [Sau lần thử tính lại](figures/wildlife/handoff/reconnect.webp) · [Viewport, đầu vào và vị trí cuộn](figures/wildlife/handoff/states.json)
- Caption xu hướng nêu đúng mẫu huấn luyện của predictor. Khoảng cá thể dùng 218 cá thể và Benchmark dùng 273 cá thể. Caption ghi số có số đo nếu biến đang xem có giá trị thiếu.

[Lệnh, phiên bản, cây mã và cây kiểm thử đã nghiệm thu](wildlife-handoff-checks.json) · [Lời Orca đọc trong luồng Gentoo](figures/wildlife/handoff/reader.txt)

## Đối chiếu với bản đã duyệt `e061863`

| Tình huống | Kết quả chạy trên ứng dụng |
| --- | --- |
| Gõ ở Dài mỏ và đưa chuột qua Cánh bơi | Ở bản cũ, gõ `44.60` có thể làm nhãn cánh bơi hiện 44,6 mm. Nay mỗi nhãn theo đúng ô của nó. Cánh bơi giữ 197 mm. Khi đổi giá trị, khối lượng và liên kết CSV cũ biến mất ngay trong lần nhập đó. |
| Đổi giao thức khi đang chọn 90% | Benchmark OLS hiện **95% cố định** cho PI cá thể. Benchmark M2 chỉ hiện dự đoán điểm. Quay lại Khoảng cá thể khôi phục 90%. Đã lặp lại chuỗi này với 95% và đọc bản ghi CSV ở mỗi lần chuyển. |
| Kiểm chứng OLS ở 95% | Biểu đồ mở đúng điểm 95% với 67/69 cá thể trong khoảng. Người xem vẫn khám phá được cả mười điểm. Kéo để cuộn giữ nguyên ID và trạng thái ghim. Bấm **Theo loài** để đọc tử số và mẫu số của từng nhóm. [Biểu đồ trước và sau](figures/wildlife/polish/coverage-1366.webp) |
| Nhập cánh bơi 197 mm cho Gentoo | Cảnh báo đối chiếu với 203–230 mm ở tập huấn luyện riêng. Chấm đặc, vòng rỗng và hai nét đứt giúp đọc miền của loài ngay trên biểu đồ. [Xu hướng trước và sau](figures/wildlife/polish/trend-1366.webp) |
| Xem toàn thân Gentoo trên điện thoại | Giữa tiêu đề và dòng tác giả có thể nhìn trọn đầu, chân và hai đầu đoạn đo. Ảnh ghi **Andrew Shiva / Wikipedia** theo yêu cầu trên trang tác phẩm. [Ảnh 390 × 844 trước và sau](figures/wildlife/polish/gentoo-390.webp) · [Tác phẩm và giấy phép](figures/wildlife/credits.md) |

Các ảnh ghép đặt bản cũ bên trái, bản mới bên phải. Mỗi nửa là ảnh chụp đúng kích thước cửa sổ ghi trong tên tệp. Vòng đối chiếu gồm 65 cặp ảnh cùng đầu vào, giao thức, mức bao phủ và trạng thái mở. 48 trường hợp giải phẫu bao phủ ba loài, hai góc nhìn và ba phép đo ở 390 và 1366 px, cùng các trường hợp Gentoo ở 320 và 430 px. [Màn đầu 1366 × 768](figures/wildlife/polish/laptop-1366.webp) · [Trang Phương pháp 1366 × 768](figures/wildlife/polish/method-1366.webp) · [Trạng thái của các cặp ảnh minh họa](figures/wildlife/polish/states.json) · [Kiểm tra trong lượt này](wildlife-checks.json)

Khi giữ phản hồi từ kernel hơn một giây, ô Dài mỏ và nhãn cùng hiện 45,2 mm, cánh bơi giữ 197 mm. Sau khi nhận phản hồi, CSV ghi hai giá trị này và OLS dự đoán 3.580,3 g. Khi ngắt WebSocket trong JupyterLab và Voilà, kết quả cũ được thu lại. Kết nối trở lại cho phép tính lại và tải CSV mới. Một lần thử riêng buộc cell khởi tạo Voilà gặp lỗi rồi mở lại thành công bằng nút trên màn hình.

Ba tác nhân kiểm tra độc lập đã rà soát bố cục, tương tác và cách trình bày kết quả khoa học. Hai điểm được chỉnh ở khung toàn thân Gentoo là khoảng trống đẩy chú thích khỏi mẫu vật và đường nối ảnh lộ rõ trên màn hình rộng. Ở bản cuối, vị trí mắt, mỏ và hai đầu đường đo đều nhìn được trong 48 trường hợp. Trên 1.882 vùng chữ đã đo trực tiếp trên nền hiển thị, mức tương phản thấp nhất là 5,33∶1 cho chữ thường và 4,00∶1 cho chữ lớn. [Ảnh toàn thân](figures/wildlife/body.webp) · [Số đo trên ảnh và kết quả kiểm tra](wildlife-checks.json)

Trong buổi demo bằng bàn phím, chỉnh cánh bơi Gentoo thành 207 mm cho ước lượng 4.878,8 g và khoảng 4.242,5–5.515,0 g. Người dùng đi tiếp qua so sánh, kiểm chứng ID ngoài khoảng và sơ đồ phương pháp. Trên máy Mac thử nghiệm, ba phiên Voilà mới có trung vị 15,742 giây đến kết quả đầu tiên. Trong phiên đã mở, trung vị là 250 ms để dự đoán tiếp và 245 ms để mở biểu đồ kiểm chứng. Điện thoại, bàn phím ảo và máy chiếu vật lý chưa được kiểm tra. [Môi trường, số đo và phạm vi kiểm tra](wildlife-checks.json)

## Ảnh và bố cục

Ba prototype có thể mở trực tiếp bằng trình duyệt từ bản clone. *The Encounter* dùng ảnh cận của Liam Quinn để thử tỷ lệ chân dung. *The Antarctic Expedition* dùng địa hình, bầu trời và khoảng trống bên trái ảnh của Christopher Michel để đặt tiêu đề cùng số dự đoán. *The Living Specimen* đặt cơ thể chim trên nền sáng như một bản minh họa giải phẫu. Bản ứng dụng phát triển từ phương án Expedition. Thước trong prototype cho phép thử chú thích, còn khối lượng ở đó là ví dụ OLS mặc định. [Ba bố cục cạnh nhau](figures/wildlife/concepts.webp) · [Prototype tương tác](figures/wildlife/concepts/index.html) · [Encounter](figures/wildlife/encounter-screen.webp) · [Expedition](figures/wildlife/target.webp) · [Living Specimen](figures/wildlife/specimen-screen.webp)

Ảnh gốc cho thấy Adélie trên bờ đá với núi băng phía xa, Chinstrap duỗi cánh giữa sỏi ở đảo Half Moon và Gentoo nổi rõ mỏ cam trên nền lạnh ở Brown Bluff. Mỗi loài dùng một ảnh duy nhất cho mọi góc nhìn. Mốc chiều dài, độ sâu mỏ và hai đầu cánh bơi được đặt riêng theo ảnh từng loài. Số mm đến từ ô nhập. [Bảng tuyển 15 ảnh](figures/wildlife/contact-sheet.webp) · [Tác giả, nguyên bản và giấy phép](figures/wildlife/credits.md) · [Sơ đồ mỏ của Palmer Penguins](https://allisonhorst.github.io/palmerpenguins/articles/art.html) · [Phương pháp đo trong nghiên cứu gốc](https://doi.org/10.1371/journal.pone.0090081)

Bản `3118861` có chủ thể lớn và ánh sáng kịch tính. Bản `73b03bb` đọc số rõ nhưng đường chia ảnh và bảng nhập chiếm giữa màn hình. Ở bản này, tên loài và khối lượng dùng cùng một lề trong ảnh. Trên điện thoại, số liệu chuyển xuống ngay dưới ảnh để nhường chỗ cho mắt và mỏ. So với Utsubo, chủ thể được đặt lệch để giữ địa hình thật. Khoảng trời sau tên loài lấy gợi ý từ *Into the Amazon*. Đường đo mảnh và cách nhóm số liệu với mẫu vật lấy gợi ý từ ảnh *Le Rorqual Commun*. Collage Paul Nicklen, Gentoo và *Frenzy* được dùng để đối chiếu ánh sáng cũng như tỷ lệ giữa chữ và ảnh. [Hai bản cũ và bản chạy thật](figures/wildlife/before-after.webp) · [Utsubo](https://utsubo.com/) · [Into the Amazon](https://bestawards.co.nz/digital/large-scale-websites/gladeye/into-the-amazon-national-geographic/) · [Below the Surface](https://developers.openai.com/showcase/below-the-surface)

Trang case study của Gladeye không tải được trong phiên đối chiếu. Phần đánh giá B dùng ảnh đã cung cấp cùng hồ sơ Best Awards. Ảnh của *Le Rorqual Commun* và trang *Below the Surface* được xem riêng.

## Ba vòng chỉnh trên trình duyệt trước bản `e061863`

1. Mặt chim và núi băng chìm vào lớp tối ở bản đầu. Mở vùng sáng quanh mặt, đưa ba lựa chọn loài về phía tiêu đề và hạ nhãn mỏ trên điện thoại để lộ mắt.
2. Mục kiểm chứng buộc người đọc đi từ nhận xét đến hình rồi tìm từng giá trị trong đoạn chữ. Đặt nhận xét sát trục biểu đồ và đưa số thực, dự đoán, sai số, hai cận cùng phần dư của ID đang trỏ vào một bảng đọc trực tiếp.
3. Ở bản kế, thanh điều khiển phân tích còn chiếm khoảng một phần ba màn hình. Đặt trạng thái và điều khiển cùng dòng để đọc ngay trục và chú thích. Trên trang dự đoán, chuyển nút toàn thân về dưới tên loài, chia thước theo mm thật và dùng màu chữ theo độ sáng ở điểm đặt nhãn. [Ảnh trước và sau của ba vòng](figures/wildlife/rounds.webp)

## Đọc kết quả

| Trang | Điểm có thể kiểm tra |
| --- | --- |
| [Dự đoán cá thể](figures/wildlife/desktop.png) | OLS mặc định cho 3.571,7 g. Khoảng cá thể ở mức mục tiêu 95% là 2.935,5–4.208,0 g. Có 67/69 cá thể test trong khoảng và MAE là 259,1 g. |
| [So sánh mô hình](figures/wildlife/compare.webp) | Năm mô hình dùng chung trục gram. Khi chuyển Benchmark, cả bốn CI bootstrap ghép cặp của ΔMAE so với OLS đều chứa 0. [Forest plot và bảng](figures/wildlife/benchmark.webp) |
| [Kiểm chứng khoảng](figures/wildlife/verify.webp) | Với M2 ở 90%, ID 119 có khối lượng 3.325,0 g, dưới cận 3.445,3 g. Ghim điểm để đọc nguyên bộ số. [ID 119](figures/wildlife/outside.png) |
| [Phương pháp](figures/wildlife/method.webp) | 342 cá thể có nhãn chia thành 273 train và 69 test. 218 cá thể dùng để học và 55 dùng để hiệu chỉnh. Hai ngưỡng 90% và 95% dựa trên sai số xếp hạng 51 và 54. |

Mức bao phủ là mục tiêu chung của quy trình split conformal dưới giả định trao đổi được. Bằng chứng thực nghiệm là tỷ lệ trên 69 cá thể test. [Ba trang phân tích trên điện thoại](figures/wildlife/analysis-mobile.webp) · [Cách tái lập trong notebook và Voilà](section-3-4-application.md)

## Kiểm thử và hiệu năng của bản đã duyệt `e061863`

Cả 40 unit test và 14 nhóm nghiệm thu đã đạt, gồm notebook từ kernel mới và fit/predict cả năm mô hình. Evaluation tạo lại tệp `report/comparison.json` giống từng byte với `73b03bb`. Chromium đã chạy hết luồng JupyterLab và Voilà. WebKit 18.4 và Firefox đã chạy hết luồng tương tác của Voilà. Các phiên độc lập chặn mọi yêu cầu ngoài localhost. Trong mười lần thử WebKit liên tiếp, đổi nhanh cánh bơi từ 196 sang 198 mm rồi bấm dự đoán đều xuất CSV cho 198 mm và OLS 3.584,3 g. [Kết quả tại e061863](https://github.com/phuctran33/regression-lab01/blob/e06186322014530b8e9203054d75d8faffc6a3de/report/wildlife-checks.json)

Ở cả ba loài, 18 tổ hợp loài, phép đo và kích thước 1366 hoặc 390 px đều có đường đo và thước đúng biến, chữ tránh mắt chim. Tại 320 × 720, nút Dự đoán bắt đầu ở y = 640 px. axe ghi nhận 0 vi phạm tự động trong 12 trạng thái của mỗi phiên Chromium và WebKit. Với 462 vùng chữ đo trên hai khung ảnh, tương phản tối thiểu là 5,33∶1 cho chữ thường và 4,13∶1 cho chữ lớn. Orca đọc OLS 3.574,2 g cùng hai cận sau khi nhập mỏ dài 44,7 mm. Khi đóng hình bằng Escape, tiêu điểm trở về nút mở rộng. [Ảnh đo trên điện thoại tại e061863](https://github.com/phuctran33/regression-lab01/blob/e06186322014530b8e9203054d75d8faffc6a3de/report/figures/wildlife/anatomy-mobile.webp)

Ba phiên Chromium mới ở 1366 × 768 cho trung vị 14,082 giây từ mở Voilà đến kết quả đầu, 185 ms cho dự đoán kế tiếp và 242 ms để mở biểu đồ kiểm chứng. Thời gian mở gồm khởi động kernel và fit mô hình trên máy thử. Ba ảnh chính là WebP 3063 × 2062, 2938 × 2938 và 3200 × 2133, tổng 1.916.654 byte. Các viewport, cảm ứng và zoom 200% được thử trong trình duyệt. Điện thoại và máy chiếu vật lý chưa được kiểm tra.
