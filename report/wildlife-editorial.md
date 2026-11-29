# Palmer Penguins · Wildlife Editorial

![Adélie trong ảnh thực địa của Christopher Michel. Bên trái là dự đoán OLS và hai cận trên cùng thước gram.](figures/wildlife/desktop.png)

Chọn đường đo trên mỏ hoặc cánh bơi để đưa tiêu điểm về ô mm tương ứng. Khi đổi từ chân dung sang toàn thân, thước giữ biến đang chọn và kính phóng đại dùng chính ảnh đó. Sau khi sửa số đo, bấm **Dự đoán** để cập nhật khối lượng, khoảng và CSV. [Điện thoại](figures/wildlife/mobile.webp) · [Góc toàn thân](figures/wildlife/body.webp) · [Chinstrap](figures/wildlife/chinstrap.webp) · [Gentoo](figures/wildlife/gentoo.webp)

## Ảnh và bố cục

Ba prototype có thể mở trực tiếp bằng trình duyệt từ bản clone. *The Encounter* dùng ảnh cận của Liam Quinn để thử tỷ lệ chân dung. *The Antarctic Expedition* dùng địa hình, bầu trời và khoảng trống bên trái ảnh của Christopher Michel để đặt tiêu đề cùng số dự đoán. *The Living Specimen* đặt cơ thể chim trên nền sáng như một bản minh họa giải phẫu. Bản ứng dụng phát triển từ phương án Expedition. Thước trong prototype cho phép thử chú thích, còn khối lượng ở đó là ví dụ OLS mặc định. [Ba bố cục cạnh nhau](figures/wildlife/concepts.webp) · [Prototype tương tác](figures/wildlife/concepts/index.html) · [Encounter](figures/wildlife/encounter-screen.webp) · [Expedition](figures/wildlife/target.webp) · [Living Specimen](figures/wildlife/specimen-screen.webp)

Ảnh gốc cho thấy Adélie trên bờ đá với núi băng phía xa, Chinstrap duỗi cánh giữa sỏi ở đảo Half Moon và Gentoo nổi rõ mỏ cam trên nền lạnh ở Brown Bluff. Mỗi loài dùng một ảnh duy nhất cho mọi góc nhìn. Mốc chiều dài, độ sâu mỏ và hai đầu cánh bơi được đặt riêng theo ảnh từng loài. Số mm đến từ ô nhập. [Bảng tuyển 15 ảnh](figures/wildlife/contact-sheet.webp) · [Tác giả, nguyên bản và giấy phép](figures/wildlife/credits.md) · [Sơ đồ mỏ của Palmer Penguins](https://allisonhorst.github.io/palmerpenguins/articles/art.html) · [Phương pháp đo trong nghiên cứu gốc](https://doi.org/10.1371/journal.pone.0090081)

Bản `3118861` có chủ thể lớn và ánh sáng kịch tính. Bản `73b03bb` đọc số rõ nhưng đường chia ảnh và bảng nhập chiếm giữa màn hình. Ở bản này, tên loài và khối lượng dùng cùng một lề trong ảnh. Trên điện thoại, số liệu chuyển xuống ngay dưới ảnh để nhường chỗ cho mắt và mỏ. So với Utsubo, chủ thể được đặt lệch để giữ địa hình thật. Khoảng trời sau tên loài lấy gợi ý từ *Into the Amazon*. Đường đo mảnh và cách nhóm số liệu với mẫu vật lấy gợi ý từ ảnh *Le Rorqual Commun*. Collage Paul Nicklen, Gentoo và *Frenzy* được dùng để đối chiếu ánh sáng cũng như tỷ lệ giữa chữ và ảnh. [Hai bản cũ và bản chạy thật](figures/wildlife/before-after.webp) · [Utsubo](https://utsubo.com/) · [Into the Amazon](https://bestawards.co.nz/digital/large-scale-websites/gladeye/into-the-amazon-national-geographic/) · [Below the Surface](https://developers.openai.com/showcase/below-the-surface)

Trang case study của Gladeye không tải được trong phiên đối chiếu. Phần đánh giá B dùng ảnh đã cung cấp cùng hồ sơ Best Awards. Ảnh của *Le Rorqual Commun* và trang *Below the Surface* được xem riêng.

## Ba vòng chỉnh trên trình duyệt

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

## Kiểm thử và hiệu năng

Cả 40 unit test và 14 nhóm nghiệm thu đã đạt, gồm notebook từ kernel mới và fit/predict cả năm mô hình. Evaluation tạo lại tệp `report/comparison.json` giống từng byte với `73b03bb`. Chromium đã chạy hết luồng JupyterLab và Voilà. WebKit 18.4 và Firefox đã chạy hết luồng tương tác của Voilà. Các phiên độc lập chặn mọi yêu cầu ngoài localhost. Trong mười lần thử WebKit liên tiếp, đổi nhanh cánh bơi từ 196 sang 198 mm rồi bấm dự đoán đều xuất CSV cho 198 mm và OLS 3.584,3 g. [Kết quả kiểm tra](wildlife-checks.json)

Ở cả ba loài, 18 tổ hợp loài, phép đo và kích thước 1366 hoặc 390 px đều có đường đo và thước đúng biến, chữ tránh mắt chim. Tại 320 × 720, nút Dự đoán bắt đầu ở y = 640 px. axe ghi nhận 0 vi phạm tự động trong 12 trạng thái của mỗi phiên Chromium và WebKit. Với 462 vùng chữ đo trên hai khung ảnh, tương phản tối thiểu là 5,33∶1 cho chữ thường và 4,13∶1 cho chữ lớn. Orca đọc OLS 3.574,2 g cùng hai cận sau khi nhập mỏ dài 44,7 mm. Khi đóng hình bằng Escape, tiêu điểm trở về nút mở rộng. [Ảnh đo trên điện thoại](figures/wildlife/anatomy-mobile.webp)

Ba phiên Chromium mới ở 1366 × 768 cho trung vị 14,082 giây từ mở Voilà đến kết quả đầu, 185 ms cho dự đoán kế tiếp và 242 ms để mở biểu đồ kiểm chứng. Thời gian mở gồm khởi động kernel và fit mô hình trên máy thử. Ba ảnh chính là WebP 3063 × 2062, 2938 × 2938 và 3200 × 2133, tổng 1.916.654 byte. Các viewport, cảm ứng và zoom 200% được thử trong trình duyệt. Điện thoại và máy chiếu vật lý chưa được kiểm tra.
