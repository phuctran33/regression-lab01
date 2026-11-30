## 3.4 Ứng dụng dự đoán khối lượng

Chạy `python -m source.present` trong môi trường đã cài requirements rồi mở địa chỉ localhost mà Voilà in ra. Trong JupyterLab, chạy toàn bộ `source/lab01.ipynb` từ kernel mới và đến mục 5. Hai cách mở dùng chung widget, dữ liệu và predictor. [Hướng dẫn cài](../README.md#chạy-notebook) · [Các phép kiểm hai entry point](wildlife-editorial.md)

### Từ mẫu vật đến khối lượng

1. Mở danh sách **Chọn cá thể mẫu**. Ba ví dụ theo loài là các hàng train đầy đủ gần trung vị nhất theo ba số đo chuẩn hóa trong loài. Hai ví dụ khác lấy cá thể nhẹ nhất và cánh bơi dài nhất trong các hàng đầy đủ.
2. Đổi loài ở dải chân dung phía trên tên loài. Chọn một trong ba ô số đo hoặc đường gióng trên ảnh để chỉnh đúng biến. Thước dùng chung có hai đầu ghi giới hạn train và cho phép điều chỉnh bằng phím mũi tên. **Đo trên toàn thân** mở khung rộng từ cùng tấm ảnh. Kính phóng đại cho thấy hai đầu mỏ khi chọn chiều dài hoặc độ sâu.
3. Chọn mô hình, chế độ và mức mục tiêu. Bấm **Dự đoán**. Kết quả bên cạnh mẫu vật hiển thị khối lượng theo gram, hai cận, MAE và tỷ lệ bao phủ thực nghiệm khi có. Trên màn hình hẹp, lần bấm này đưa tiêu điểm tới kết quả.
4. Mở **Xem biểu đồ**, chọn điểm, trỏ hoặc chạm vào dấu để xem thông tin. **Ghim điểm** giữ quan sát khi di chuyển chuột. **Mở rộng biểu đồ** giữ ID đã chọn. Nhấn **Esc** để quay về nút mở hình. Các bảng có thể cuộn bằng bàn phím.
5. **Tải CSV** xuất một bản ghi UTF-8 chứa năm đầu vào, predictor, chế độ, số mẫu fit, kết quả, hai cận và các metric phù hợp. **Đặt lại** đưa toàn bộ ứng dụng về ví dụ OLS mặc định. [Màn hình laptop](figures/wildlife/desktop.png) · [Màn hình điện thoại](figures/wildlife/mobile.webp)

Ba tấm ảnh thực địa ghi tên loài, địa điểm và tác giả. Các mốc trên ảnh chỉ vị trí giải phẫu. Số mm lấy từ ô nhập, còn khối lượng và khoảng xuất phát từ mô hình. Trên điện thoại, khi xem toàn thân, tiêu đề và credit có chỗ riêng để đầu, chân và đường đo đều nhìn rõ. [Nguồn ảnh và giấy phép](figures/wildlife/credits.md)

Gõ hoặc dán `44,7` hay `44.7` đều cho 44,7 mm. Ô sai giữ nguyên nội dung và báo lỗi tại chỗ. Giá trị phải nằm trong miền train và theo bước của trường. Ví dụ, với Gentoo ở chế độ **Khoảng cá thể**, cánh bơi 197 mm nằm ngoài dải 203–230 mm quan sát trên tập huấn luyện riêng. Cảnh báo đặt cạnh kết quả và có nút **Chỉnh cánh bơi**. Vẫn có thể dự đoán với số đo này. Bấm **Phạm vi đối chiếu** dưới biểu mẫu để đọc nguồn mẫu, số cá thể và giới hạn khi diễn giải các biên theo từng biến.

Sau khi kết nối trở lại, biểu mẫu hiển thị giá trị đã được kernel xác nhận. Xem lại các ô trước khi chọn **Tính lại kết quả**. **Đặt lại** khôi phục ví dụ ban đầu và tính lại. Nếu kernel đã dừng, mở lại Voilà hoặc khởi động lại kernel và chạy lại notebook.

### Hai chế độ

| | Khoảng cá thể | Benchmark |
| --- | --- | --- |
| Predictor | Chọn cấu hình và fit trên 218 cá thể. Hiệu chỉnh bán kính split conformal bằng 55 cá thể riêng. | Mô hình ở mục 3 của notebook, fit trên toàn bộ 273 mẫu train. |
| Kết quả | Dự đoán điểm và khoảng cho một cá thể ở mục tiêu 90% hoặc 95%. | Dự đoán điểm. Riêng OLS có CI 95% cho trung bình có điều kiện và PI 95% cho cá thể mới theo các giả định OLS cổ điển. |
| Đối chiếu | Kiểm bao nhiêu khối lượng thật rơi vào khoảng trên 69 ID test. | Đọc MAE, MSE, RMSE, R², CV cố định và nested CV. Bốn CI bootstrap ghép cặp 95% thể hiện độ bất định của ΔMAE so với OLS. |

Mặc định, OLS dự đoán **3.571,7 g**, khoảng cá thể mục tiêu 95% **2.935,5–4.208,0 g**. Khối lượng thật của **67/69** cá thể test nằm trong khoảng (97,1%). Mục tiêu bao phủ áp dụng cho nhiều cá thể trao đổi được với mẫu hiệu chỉnh. Mỗi mô hình có bán kính riêng ở từng mức. [Bằng chứng thống kê](comparison.json)

Sửa một cá thể làm kết quả và CSV của cá thể đó chờ tính lại. Biểu đồ kiểm chứng và bảng Benchmark của tập test vẫn xem được. Bộ chọn 90%/95% chỉ hiện trong chế độ **Khoảng cá thể** và nhớ mức đã chọn. Với OLS ở Benchmark, dòng **95% cố định** cho biết mức PI cá thể. Hai tab cần khoảng đã hiệu chỉnh có nút **Chuyển sang Khoảng cá thể** ngay tại chỗ.

### Đọc các biểu đồ

| Màn | Cách kiểm |
| --- | --- |
| Dự đoán cá thể | Xu hướng thay một biến và giữ nguyên bốn biến còn lại. Chấm đặc là loài đang chọn, vòng rỗng là loài khác. Hai nét đứt giới hạn miền số đo quan sát của loài trong tập dùng để fit predictor. Histogram dùng phần dư có dấu bằng thực tế trừ dự đoán. Boxplot theo loài dùng sai số tuyệt đối. Hình thực tế–dự đoán dùng đường y = x. |
| So sánh mô hình | Năm khoảng dùng chung trục gram. Dấu giữa là dự đoán điểm, độ dài đoạn là độ rộng khoảng. Ở Benchmark, xem hai phía đường ΔMAE = 0 rồi mở bảng năm mô hình. [Benchmark](figures/wildlife/benchmark.webp) |
| Kiểm chứng khoảng | Chọn một ID có dấu × và đọc số thực, số dự đoán, cận dưới và cận trên. Bộ đọc ngay dưới hình cho biết phần dư và sai số tuyệt đối. Mở chi tiết để xem độ rộng. Với M2 mức 90%, ID 119 có khối lượng 3.325,0 g, dưới cận 3.445,3 g. [ID 119](figures/wildlife/outside.png) |
| Phương pháp | Đọc nhánh 342 → 273 train + 69 test, rồi 273 → 218 học + 55 hiệu chỉnh. Lần theo đường sai số hiệu chỉnh rồi mở bảy bước, công thức hạng và giả định. Với 55 điểm, mức 90% dùng hạng 51 và mức 95% dùng hạng 54. [Hình phương pháp](figures/wildlife/method.webp) |

### Demo hai phút

| Thời gian | Thao tác | Kết quả cần đọc |
| --- | --- | --- |
| 0:00–0:25 | Từ mặc định, chọn chiều dài mỏ trên hình, gõ **44,7**, bấm **Dự đoán**. | Chú thích và thanh trượt đổi cùng nhau. OLS cho 3.574,2 g và khoảng 2.937,9–4.210,5 g. |
| 0:25–0:43 | Chọn **Gentoo · gần trung vị**, bấm **Dự đoán**, mở **So sánh mô hình**. | Xem mỏ cam và mảng trắng trên đầu. Đối chiếu năm dự đoán điểm và độ rộng khoảng trên một thước gram. |
| 0:43–1:08 | Chọn M2, mức 90%, mở **Kiểm chứng khoảng**, chọn ID 119 rồi ghim điểm. Đổi sang 95%. | Ở 90% có 62/69 trong và 7 ngoài. Ở 95% chỉ còn 1 ngoài trên cùng 69 ID. |
| 1:08–1:27 | Mở **Phương pháp**, đọc ba giai đoạn và điểm phân vị. | Phân biệt 218 mẫu học, 55 mẫu hiệu chỉnh và 69 mẫu test. |
| 1:27–1:48 | Mở **So sánh mô hình**, chọn **Benchmark**. Mở bảng chỉ số. | Cả bốn CI ghép cặp của ΔMAE đi qua 0. Thử đổi mô hình, bảng vẫn hiện. |
| 1:48–2:00 | Bấm **Dự đoán**, tải CSV của cấu hình hiện hành rồi **Đặt lại**. | Kiểm tên mô hình, protocol và khối lượng trong CSV. Giao diện trở về Adélie và OLS mặc định. |

### Ví dụ số để tái lập riêng chế độ benchmark

Chọn **Benchmark** và bật **So sánh các mô hình sẵn sàng** để tái hiện các giá trị trong bảng. Bấm **Dự đoán** sau khi đổi cá thể, mô hình, chế độ hoặc mức bao phủ. Đổi biểu đồ, biến hiển thị hoặc bật so sánh cập nhật ngay dự đoán đang xem.

| Demo | Đầu vào ban đầu | Giá trị ban đầu | Thao tác và giá trị cập nhật |
| --- | --- | ---: | --- |
| OLS, xu hướng theo cánh bơi | Adelie cái, cánh bơi 190 mm, mỏ dài 38,5 mm, mỏ sâu 17,9 mm | 3.469,9 g | Xem CI [3.403,0 đến 3.536,9] g và PI [2.904,4 đến 4.035,5] g. Chọn biểu đồ cánh bơi, tăng lên 205 mm. OLS dự đoán 3.664,5 g và M3 dự đoán 3.664,7 g. |
| M3, xu hướng theo độ sâu mỏ | Gentoo đực, cánh bơi 215 mm, mỏ dài 49 mm, mỏ sâu 15 mm | 5.281,2 g | Chọn biểu đồ độ sâu mỏ, tăng lên 16 mm. M3 dự đoán 5.366,6 g và OLS dự đoán 5.360,1 g. |
| Tiếp tục demo M3 với biến phân loại | Giữ các số đo sau thay đổi ở dòng trên | 5.366,6 g | Chọn biểu đồ giới tính và đổi sang **Cái**. M3 dự đoán 4.957,8 g. |

Ở demo OLS, khi thay duy nhất chiều dài cánh bơi, dự đoán tăng theo đường thẳng với độ dốc cố định. Ở demo M3, thay độ sâu mỏ đánh giá spline tại một điểm mới. Đổi giới tính thay hiệu ứng phân loại trong M3 trong khi các đóng góp của ba spline giữ nguyên. Các kịch bản là biến thiên có điều kiện theo mô hình, với các đầu vào do người dùng giữ cố định.

### Bàn giao

Cả năm mô hình dùng chung giao diện. Báo cáo Huber giải thích điểm ảnh hưởng và độ nhạy của M4 khi fit lại. [Báo cáo M4](huber-m4-week2.md) Phần đối chiếu hiệu năng OLS/M3 và liên kết đến các bàn giao hiện có nằm ở mục 3.3. [Đánh giá và diễn giải](section-3-3-evaluation.md)
