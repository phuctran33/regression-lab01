# Palmer Penguins · Sổ ảnh thực địa

Phiên bản đối chứng `73b03bb`. [Giao diện Wildlife Editorial và kết quả kiểm tra mới](wildlife-editorial.md)

![Giao diện chạy trong Voilà với ảnh Adélie của Godot13.](figures/field-plates/desktop.png)

Chạm vào mỏ Adélie để mở kính đo. Ảnh chân dung và toàn thân cùng lấy từ tấm ảnh chụp ở vịnh Hope. Ba ô nhập dùng chung một thước mm. Khối lượng và khoảng cá thể giữ nguyên vị trí khi khung ảnh thay đổi. [Điện thoại](figures/field-plates/mobile.webp) · [Ba loài và góc toàn thân](figures/field-plates/specimens.webp)

## Từ phác thảo đến ứng dụng

Hai phác thảo toàn màn hình được dựng và thử trên trình duyệt trước khi làm giao diện. Phương án A đặt chân dung trong ánh hoàng hôn. Phương án B nhìn mẫu vật ngang qua làn nước. Bản chạy thử tiếp theo dùng một ảnh thực địa và dành lề bên cho số liệu. Đây là bố cục được chọn. Các con số trong hai phác thảo chỉ dùng để thử cách dàn trang. [Hai phác thảo](figures/field-plates/concepts.webp) · [Thử trực tiếp trong bản clone](figures/field-plates/concepts.html) · [Bản thử bằng ảnh thực địa](figures/field-plates/target.webp) · [Bản đối chứng 3118861](figures/cinematic/desktop.png)

Ba lần chỉnh từ ảnh chụp trình duyệt đã thay đổi cách dùng màn hình.

- Trang so sánh ban đầu có một khoảng trống lớn trước hình. Đưa kết luận vào cùng cột với biểu đồ cho phép đọc ngay độ rộng khoảng của năm mô hình.
- Ba thanh trượt và nút đổi góc nằm trên ảnh chia sự chú ý. Một thước có vạch chia phục vụ số đo đang chọn. Nút toàn thân nằm cùng dòng ghi nguồn dưới ảnh.
- Ở bản thử đầu của thước chung, thước che giá trị trên điện thoại. Bản sau dành một dòng cho thước, đủ chỗ cho tên mô hình, thu gọn phần chọn mô hình ở các trang phân tích và căn hai nhánh hiệu chỉnh đúng theo tỷ lệ mẫu. [Ảnh qua các vòng](figures/field-plates/rounds.webp) · [Ba trang phân tích trên điện thoại](figures/field-plates/analysis-mobile.webp)

## Ảnh thực địa

| Loài | Nơi chụp và tác giả | Giấy phép ảnh |
| --- | --- | --- |
| Adélie | Vịnh Hope, bán đảo Trinity. [Godot13, Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Hope_Bay-2016-Trinity_Peninsula%E2%80%93Ad%C3%A9lie_penguin_(Pygoscelis_adeliae)_02.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Chinstrap | Đảo Astrolabe. [Sterling Sheehy, iNaturalist](https://www.inaturalist.org/photos/248703) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Gentoo | Nam Georgia và Nam Sandwich. [Helen Bovill, iNaturalist](https://www.inaturalist.org/photos/732025624) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

Ảnh đã được đổi kích thước, mã hóa WebP và cắt khung cho chân dung, hình thu nhỏ và kính đo. Các bản cắt giữ giấy phép tương ứng. Ảnh xác định vị trí giải phẫu của loài. Số mm lấy từ ô nhập của người dùng và dữ liệu huấn luyện lấy từ Palmer Penguins. Ảnh và phông chữ được đóng gói để dùng ngoại tuyến. [Nguồn ảnh và tọa độ từng mốc](../source/ui/field-plates/collection.json)

## Đối chiếu thị giác

Chân dung Utsubo gợi cách đặt mắt và hướng nhìn làm điểm tựa. Khoảng trời và tỷ lệ chữ của *Into the Amazon* dẫn tới việc để tuyết, chân dung và lề trống chia nhịp trang. Từ ảnh *Le Rorqual Commun*, chi tiết được giữ là đường gióng mảnh từ cơ thể đến đúng một số đo. [Utsubo](https://utsubo.com/) · [Gladeye](https://www.gladeye.com/work/into-the-amazon) · [Below the Surface](https://developers.openai.com/showcase/below-the-surface)

## Kiểm tra trên dữ liệu thật

Với Adélie mặc định, OLS cho **3.571,7 g**, khoảng mục tiêu 95% từ **2.935,5 đến 4.208,0 g**. Trên 69 cá thể test có 67 cá thể nằm trong khoảng. Ở M2 mức 90%, ID 119 có khối lượng thật 3.325,0 g và cận dưới 3.445,3 g. [ID 119](figures/field-plates/outside.png) · [Benchmark](figures/field-plates/benchmark.webp) · [Sơ đồ hiệu chỉnh](figures/field-plates/method.webp)

Cả 40 unit test và 14 nhóm nghiệm thu đều đạt, gồm fit/predict của năm mô hình và chạy notebook từ kernel mới. Lần chạy lại evaluation khớp từng byte với `report/comparison.json`. Hai luồng JupyterLab và Voilà đã được thao tác trong Chromium. WebKit 18.4 và Firefox 159 cũng chạy hết luồng dự đoán trong Voilà khi chặn kết nối ngoài localhost.

axe-core ghi nhận 0 vi phạm ở 12 trạng thái của mỗi phiên Chromium và WebKit. Trên Firefox, đã kiểm riêng 70 quy tắc ở màn hình đầu. Với những nhãn cần xem bằng mắt, phép đo trên 390 vùng chữ của ba loài và hai góc nhìn cho tỷ lệ tương phản thấp nhất 5,59:1. Trong phiên Orca 43.1, khi nhập mỏ dài 44,7 mm, trình đọc phát âm kết quả OLS 3.574,2 g cùng hai cận và trả tiêu điểm đúng nút khi đóng biểu đồ. [Chi tiết phép kiểm](field-plate-checks.json)
