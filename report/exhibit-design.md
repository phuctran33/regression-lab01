# Thiết kế triển lãm Palmer Penguins

Hồ sơ thiết kế của bản `edc17b1`. [Hồ sơ của bản điện ảnh](cinematic-design.md)

Giảng viên có thể chọn một cá thể, nhìn vị trí lấy số đo trên hình chim, chạy dự đoán và kiểm tra một trường hợp sai lệch trên dữ liệu thật. Màn hình sử dụng ánh sáng lạnh của một tủ mẫu vật. Phần số liệu có nền đơn sắc để đọc được khi chiếu.

## Bảng tham chiếu thị giác

| Tham chiếu | Quyết định trong Lab 01 |
| --- | --- |
| Tranh chim theo loài của Cornell | Dùng tư thế và hình thái riêng cho từng loài. Phóng đại chính hình đang xem để đối chiếu với toàn thân. [Wall of Birds](https://academy.allaboutbirds.org/wall-of-birds-project/) |
| Triển lãm Deep Time của Smithsonian | Cho người xem đi từ mẫu vật đến một câu hỏi có thể kiểm chứng. Với Lab 01, dấu × dẫn đến khối lượng thật và hai cận của chính ID đó. [Deep Time](https://naturalhistory.si.edu/exhibits/david-h-koch-hall-fossils-deep-time) |
| Các trạm khám phá của Exploratorium | Đặt thao tác ngay cạnh đối tượng. Chọn đường đo sẽ đưa con trỏ về ô số, chọn một điểm có thể ghim giải thích ngay trên hình. [Exhibits](https://www.exploratorium.edu/exhibits/) |
| Bảng nhận diện và quy ước đo | Đối chiếu viền mắt Adélie, sọc dưới cằm Chinstrap, mảng trắng trên đầu và mỏ cam Gentoo. Chiều dài và độ sâu mỏ có hai cặp mốc riêng. [Australian Antarctic Program](https://www.antarctica.gov.au/site/assets/files/45511/aad-penguin-poster.pdf) · [Sơ đồ đo do nhóm dữ liệu xác nhận](https://allisonhorst.github.io/palmerpenguins/articles/art.html) |

Xanh đêm `#102e32` dành cho khối lượng và khoảng dự đoán. Nền mẫu vật `#edf2ee` tách được cả bộ lông đen và phần bụng trắng. Cam đất `#913e17` đi cùng đường đo dày, hai đầu mút và giá trị mm. Điểm ngoài khoảng mang dấu ×. Mỗi mô hình có màu và ký hiệu riêng trong các hình so sánh.

Bricolage Grotesque cục bộ dùng cho tên ứng dụng, loài và tiêu đề. Tên khoa học dùng Georgia italic. Biểu mẫu, trục và bảng ưu tiên chữ dễ đọc, dùng chữ số đều bề rộng trong giao diện. Phông Bricolage đi kèm giấy phép SIL OFL. [Giấy phép font](../source/ui/fonts/OFL.txt)

## Ba bố cục đã render

Cả ba ảnh ở 1366 × 768 dùng widget đang chạy và cùng kết quả OLS mặc định. Những phương án này được chụp ở vòng chọn bố cục, trước lần tinh chỉnh kính phóng đại và thanh thao tác.

| Cách bố trí | Kết quả khi xem trực tiếp |
| --- | --- |
| Bàn đo bên trái, mẫu vật và kết quả bên phải | **Được chọn.** Người đọc có thể giữ tay ở biểu mẫu và theo dõi hình. Khoảng mục tiêu nằm ngay cạnh khối lượng. Màu nền sáng giữ được tương phản ở cả hình toàn thân và cận mỏ. [Ảnh phương án](figures/application/prototype-reading.webp) |
| Mẫu vật trên nền tối bên trái, biểu mẫu bên phải | Phần bụng và dải kết quả hiện rõ khi chiếu. Lông đầu và lưng hòa vào nền, và hướng đọc bắt đầu xa thao tác chọn cá thể. [Ảnh phương án](figures/application/prototype-gallery.webp) |
| Toàn cảnh mẫu vật và số liệu ở trên, bàn nhập bên dưới | Có thể đọc kết quả ngay. Mắt phải đi qua toàn bộ tủ trưng bày mới đến thao tác bắt đầu. [Ảnh phương án](figures/application/prototype-panorama.webp) |

## Ba mẫu vật và bốn bản vẽ

| Adélie | Chinstrap | Gentoo |
| --- | --- | --- |
| [Mẫu vật và viền mắt](figures/application/species-adelie.webp) | [Mẫu vật và dải đen dưới cằm](figures/application/species-chinstrap.webp) | [Mẫu vật và mỏ cam](figures/application/species-gentoo.webp) |

ImageGen tạo bốn bản gốc độc lập. Cả bốn dùng phong cách minh họa điểu học bằng gouache và chì màu, toàn thân nhìn nghiêng sang phải, nền trong suốt, thấy vai và chóp cánh. Yêu cầu riêng của Adélie là đầu đen, viền mắt trắng và mỏ ngắn. Chinstrap có mặt trắng, dải đen dưới cằm và mỏ thon. Gentoo có mảng trắng trên đầu, mỏ cam và đuôi dài. Bản Adélie thứ hai thử nét khắc và đầu ngẩng cao hơn. Bản được chọn có trục mỏ dễ theo dõi khi phóng và nét vẽ gần hai loài còn lại. [Phương án minh họa Adélie thứ hai](figures/application/alternative-adelie.webp)

Hình này minh họa loài. Các điểm neo trên từng bản vẽ chỉ vị trí phép đo. Cách vẽ, kích cỡ trên màn hình và tỷ lệ phóng đại không mã hóa ba số đo của cá thể. Đơn vị mm trên chú thích luôn đến từ biểu mẫu. Mỗi trình duyệt nhận một bản WebP cho mỗi loài và dùng lại cùng ảnh cho toàn thân, cận mỏ và ảnh xem nhanh trên mobile. [Ba asset được bàn giao](../source/ui/specimens/) · [Điểm neo](../source/ui/anatomy.js)

Đồ họa mới được tạo cho Lab 01. Nhóm tiếp tục dùng CC BY 4.0 cho phần minh họa và lớp chú thích mà nhóm có quyền cấp phép. Ghi công “Lab 01 Regression, minh họa có hỗ trợ ImageGen”. Các trang tham khảo cung cấp mô tả hình thái và phương pháp đo. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Frontend Design hướng dẫn chọn điểm nhìn chính. Design System hướng dẫn chọn màu cho vật liệu, số liệu và trạng thái. UI/UX Pro Max hỗ trợ rà bàn phím, kích thước vùng chạm và cách hiển thị lỗi. Skill Installer dùng để kiểm danh mục và cài skill Playwright của OpenAI ở commit `49f948f` sau khi đọc mã wrapper và giấy phép Apache 2.0. Playwright, axe-core, Matplotlib, anywidget và Voilà dùng trong khâu triển khai và nghiệm thu cục bộ. [Skill Playwright đã kiểm tra](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431/skills/.curated/playwright) · [Kiểm thử và giới hạn](ui-audit.md)
