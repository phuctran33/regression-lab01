---
title: "Dự đoán khối lượng cơ thể chim cánh cụt"
subtitle: "Hồi quy tuyến tính và các mô hình mở rộng trên Palmer Penguins"
members:
  - name: Tiết Trọng Khiêm
    id: "24127058"
  - name: Nguyễn Khang Hy
  - name: Nguyễn Đức Hưng
  - name: Trần Thiên Phúc
date: "Tháng 11–12 năm 2026"
lang: vi-VN
---

> Tài liệu đối chiếu chi tiết của nhánh nghiệm thu. Bản nộp hiện hành được biên dịch từ [mã nguồn LaTeX HCMUS](latex/main.tex). [Mở PDF](integration.pdf)

# Tóm tắt {.unnumbered .unlisted}

Nhóm dự đoán khối lượng một cá thể chim cánh cụt từ ba số đo hình thái, loài và giới tính trên bộ Palmer Penguins. Sau khi loại hai hàng thiếu nhãn, 342 quan sát được chia thành 273 mẫu huấn luyện và 69 mẫu kiểm tra. Năm mô hình gồm bình phương tối thiểu thông thường (OLS), Ridge, cơ sở B-spline bậc ba, spline bậc ba tự nhiên làm mượt cộng tính và Huber. Nhóm so sánh chúng bằng bootstrap theo cặp trên cùng tập kiểm tra, kiểm định chéo có chọn biến lồng nhau và dự đoán năm sau từ các năm trước.

Trên tập kiểm tra, OLS đạt MAE 256,68 g và RMSE 307,01 g, so với MAE 620,29 g của dự đoán bằng trung vị huấn luyện. M2 có MAE thấp nhất (252,93 g) và Huber có RMSE thấp nhất (304,67 g). Cả bốn khoảng tin cậy 95% của chênh lệch MAE so với OLS đều chứa 0. Ridge giảm nhẹ độ biến thiên của hệ số giữa các fold. Khi bỏ chung ba quan sát có Cook lớn nhất trên tập huấn luyện, mức thay đổi dự đoán trung bình là 7,57 g với Huber và 13,72 g với OLS. Khoảng dự đoán conformal có bề rộng khoảng 1,02–1,36 kg tùy mô hình và mức mục tiêu.

Năm biến đầu vào cải thiện dự đoán rõ rệt so với mốc hằng. Mức chênh giữa các biến thể còn nhỏ trên dữ liệu này. OLS cung cấp một mốc dễ diễn giải, còn khoảng dự đoán giúp thể hiện sai số có thể gặp ở cấp cá thể. Thứ hạng và độ bao phủ phản ánh lượt đánh giá hồi cứu trên mẫu hiện có.

<!-- CONTENTS -->

<!-- PAGE -->

<a id="bai-toan"></a>

# Bài toán và động lực

## Mục tiêu dự đoán

Khi có số đo hình thái nhưng chưa có số cân, một giá trị dự đoán theo gam giúp ước lượng khối lượng của cá thể. Sai số và khoảng dự đoán quyết định mức hữu ích của ước lượng đó. Theo phạm vi đề Lab 01, nhóm xây dựng và giải thích các mô hình hồi quy có giám sát cho một đáp ứng liên tục, đồng thời đưa mô hình đã huấn luyện vào một ứng dụng nhận dữ liệu mới. [\[1\]](#ref-brief)

Mỗi hàng biểu diễn một cá thể trong bộ dữ liệu. Đích $Y$ là khối lượng cơ thể, lưu bằng biến *body_mass_g* (g). Đầu vào gồm chiều dài cánh bơi, chiều dài mỏ và độ sâu mỏ (đều đo bằng mm), cùng loài và giới tính. Các loài trong mẫu là Adelie, Chinstrap và Gentoo. Giới tính có hai mức quan sát là cái và đực, kèm một số hàng bỏ trống. Mô hình ước lượng $\hat y$ từ các thông tin có thể nhập trước khi dự đoán. [\[2\]](#ref-palmer)

Ba loài tạo ra độ biến thiên giữa nhóm và trong cùng nhóm. Vì vậy, Palmer Penguins cho phép kiểm tra cả hai nguồn thông tin, chẳng hạn chiều dài cánh bơi trong một loài và mức dịch dự đoán giữa các loài khi giữ nguyên số đo. Hồi quy tuyến tính cho phép mô tả các mối liên hệ có điều kiện bằng hệ số. Các biến thể thay đổi một khía cạnh của OLS để kiểm tra ảnh hưởng của phạt hệ số, độ cong và cách xử lý phần dư lớn. [\[3\]](#ref-gorman), [\[4\]](#ref-islp)

## Câu hỏi nghiên cứu

1. Ba số đo cùng loài và giới tính giúp dự đoán khối lượng tốt hơn bao nhiêu so với một giá trị hằng?
2. Phạt L2 thay đổi độ ổn định của hệ số và sai số dự đoán như thế nào?
3. Mức độ cong của hai mô hình spline có đi cùng cải thiện sai số ngoài mẫu?
4. Khi bỏ các quan sát có ảnh hưởng trên tập huấn luyện, dự đoán Huber thay đổi bao nhiêu so với OLS?
5. Khoảng dự đoán cho một cá thể rộng đến đâu và bao phủ bao nhiêu quan sát trên tập kiểm tra?

## Phân công nghiên cứu

| Thành viên | Đóng góp vào phân tích chung |
| -------------------------- | ---------------------------------------------------------------- |
| Tiết Trọng Khiêm | M1 Ridge, đa cộng tuyến, đường hệ số và độ ổn định |
| Nguyễn Khang Hy | M2 cơ sở B-spline, so sánh và kiểm định độ cong |
| Nguyễn Đức Hưng | OLS và M3 spline làm mượt, suy luận, khoảng dự đoán và ứng dụng |
| Trần Thiên Phúc | EDA và kiểm định dữ liệu, M4 Huber và phân tích độ nhạy |

Table: Phần việc được đối chiếu với mã nguồn, issue và pull request của nhóm. {#tbl-team}

<!-- PAGE -->

<a id="du-lieu"></a>

# Dữ liệu và phân tích khám phá

## Nguồn và chất lượng dữ liệu

Horst, Hill và Gorman đóng gói bộ dữ liệu Palmer Penguins dựa trên dữ liệu của chương trình Palmer Station Long-Term Ecological Research. Bản CSV giản lược gồm 344 hàng, tám thuộc tính và ba đợt thu thập từ 2007 đến 2009 tại Biscoe, Dream và Torgersen. Dữ liệu được công bố với giấy phép CC0. Bài báo gốc mô tả bối cảnh thu thập. Các kết luận dưới đây dựa vào thực nghiệm của nhóm trên CSV. [\[2\]](#ref-palmer), [\[3\]](#ref-gorman)

<!-- RESULTS missing -->
| Thuộc tính | Kiểu, đơn vị | Gốc (344) | Train (273) | Test (69) |
| --- | --- | ---: | ---: | ---: |
| Loài (species) | Danh mục | 0 | 0 | 0 |
| Đảo (island) | Danh mục | 0 | 0 | 0 |
| Chiều dài mỏ (bill_length_mm) | Số, mm | 2 | 0 | 0 |
| Độ sâu mỏ (bill_depth_mm) | Số, mm | 2 | 0 | 0 |
| Chiều dài cánh bơi (flipper_length_mm) | Số, mm | 2 | 0 | 0 |
| Khối lượng (body_mass_g) | Số, g | 2 | 0 | 0 |
| Giới tính (sex) | Danh mục | 11 | 5 | 4 |
| Năm (year) | Số nguyên | 0 | 0 | 0 |

Table: Từ điển dữ liệu và số giá trị thiếu trước khi điền khuyết. {#tbl-missing}
<!-- END RESULTS -->

Hai hàng có chỉ số CSV 3 và 271 thiếu đồng thời đích và cả ba số đo, nên bị loại trước khi chia tập. Chỉ số CSV trong báo cáo tính từ 0, bỏ qua hàng tiêu đề. Nhóm chia ngẫu nhiên 80/20 bằng seed 42, giữ 273 mẫu huấn luyện (train) và 69 mẫu kiểm tra (test), không phân tầng. Sau khi loại hai hàng thiếu nhãn, giới tính còn thiếu ở chín mẫu, gồm năm mẫu train và bốn mẫu test. Ba số đo của 342 mẫu còn lại đều có giá trị.

## Tiền xử lý trong từng lượt huấn luyện

Nhánh số của OLS, M1, M3 và M4 điền trung vị rồi chuẩn hóa theo $z_j=(x_j-\bar x_j)/s_j$, trong đó $s_j$ là độ lệch chuẩn quần thể của số đo đã điền trên phần fit. Phép điền số bảo đảm pipeline xử lý được đầu vào thiếu trong các API có hỗ trợ. M2 giữ phép điền trung vị và thay chuẩn hóa bằng biến đổi B-spline học từ miền số đo của phần fit. [\[4\]](#ref-islp), [\[5\]](#ref-sklearn)

Nhánh danh mục điền mức xuất hiện nhiều nhất, mã hóa one-hot và bỏ mức đầu tiên để có nhóm tham chiếu. Với dữ liệu này, Adelie và giới tính cái là hai mức tham chiếu, và mode giới tính của toàn train là cái. Mức chưa gặp trong phần fit nhận toàn số 0 trong khối chỉ báo tương ứng. Về phép tính, khối đó cho cùng hiệu ứng với mức tham chiếu. Đây là quy ước của encoder và cần thận trọng khi suy rộng sang loài ngoài dữ liệu. [\[5\]](#ref-sklearn)

Ở mỗi fold, pipeline học trung vị, mode, số liệu chuẩn hóa, mức phân loại và mốc spline từ phần fit. Phần giữ lại chỉ đi qua các phép biến đổi đã học. Quy trình này áp dụng cả cho các fold dùng để chọn cấu hình. Trong năm fold của M2, mã kiểm tra xác nhận trung vị và biên mốc lấy từ phần fit, kể cả khi tập validation có số đo vượt biên.

<!-- PAGE -->

## Phân phối khối lượng và tương quan

Tập train có khối lượng trung vị 4.000 g, khoảng tứ phân vị 1.300 g và độ lệch chuẩn mẫu 814,24 g. Trung vị khối lượng Gentoo là 5.050 g, còn Adelie và Chinstrap cùng ở 3.700 g. Sự khác biệt này gợi ý rằng so sánh thuần túy trên dữ liệu gộp có thể trộn quan hệ hình thái trong từng loài với chênh lệch giữa các loài.

![Phân bố khối lượng trên train theo loài (trái) và hộp theo loài, giới tính đã ghi nhận (phải). Mỗi hộp biểu diễn Q1–Q3, vạch trong hộp là trung vị.](figures/final/eda-mass.png){#fig-mass width=99%}

<!-- RESULTS pearson -->
| Nhóm | n | Cánh bơi | Dài mỏ | Sâu mỏ |
| -------------- | -----: | -----------------------: | -----------------------: | -------------------------: |
| Gộp | 273 | 0,87 [0,84 đến 0,89] | 0,58 [0,50 đến 0,66] | −0,47 [−0,54 đến −0,41] |
| Adelie | 116 | 0,42 [0,28 đến 0,54] | 0,52 [0,39 đến 0,64] | 0,59 [0,48 đến 0,69] |
| Chinstrap | 57 | 0,63 [0,48 đến 0,76] | 0,50 [0,32 đến 0,65] | 0,60 [0,40 đến 0,75] |
| Gentoo | 100 | 0,69 [0,59 đến 0,78] | 0,66 [0,56 đến 0,74] | 0,71 [0,62 đến 0,80] |

Table: Pearson r [CI bootstrap 95%] của số đo với khối lượng trên train. {#tbl-pearson}
<!-- END RESULTS -->

CI trong [bảng tương quan](#tbl-pearson) dùng bootstrap percentile 2.000 lượt lấy cặp số đo–khối lượng. Kiểm định hai phía dùng 9.999 lượt hoán vị cho giả thuyết không có liên hệ theo cơ chế hoán vị. Cả 12 giá trị $p$ quan sát được là 0,0002, mức thấp nhất với cách tính hai phía ở số lượt này. Các CI và $p$ mô tả từng phép so sánh thăm dò. Spearman cho cùng hướng đảo dấu của độ sâu mỏ, với $\rho=-0{,}435$ khi gộp và từ $0{,}564$ đến $0{,}751$ trong từng loài. [\[4\]](#ref-islp), [\[6\]](#ref-scipy)

![Ba số đo và khối lượng trên train. Màu theo loài như ở hình phân bố. Đường LOWESS mô tả xu hướng trong loài, đường đứt ở ô độ sâu mỏ là hồi quy tuyến tính gộp.](figures/final/eda-measurements.png){#fig-measurements width=99%}

Độ sâu mỏ có $r=-0{,}475$ khi gộp và $r>0$ trong cả ba loài. Gentoo vừa có mỏ nông hơn trung bình (15,02 mm so với 18,29 và 18,40 mm ở hai loài còn lại trên 268 ca đủ thông tin), vừa có khối lượng trung bình cao hơn. Cấu trúc giữa loài kéo xu hướng gộp xuống dù xu hướng trong loài đi lên, một dạng đảo dấu Simpson. Hồi quy phụ cho độ dốc gộp −197,52 g/mm và độ dốc +253,44 g/mm khi điều chỉnh theo loài. Kiểm định HC3 cho tương tác độ sâu × loài có $p=0{,}0030$, cho thấy mô hình độ dốc chung là một phép giản lược. Khi phân tầng chỉ theo giới tính, tương quan vẫn âm ở cả hai nhóm. Đảo cũng không thay thế được loài trong lần lấy mẫu này vì Biscoe gồm cả Gentoo và Adelie, còn Torgersen chỉ có Adelie trong nhóm ca đầy đủ.

<!-- PAGE -->

## Khác biệt giữa nhóm và lựa chọn đầu vào

Welch ANOVA trên train kiểm tra giả thuyết ba loài có cùng khối lượng trung bình khi cho phép phương sai khác nhau. Kết quả $F(2,155{,}73)=274{,}07$, $p=9{,}74\times10^{-52}$. Kiểm định Welch từng cặp có hiệu chỉnh Holm cho thấy Gentoo nặng hơn Adelie khoảng 1.405 g trên dữ liệu thô. Chênh lệch Chinstrap − Adelie là 18,67 g với CI 95% từ −111,64 đến 148,98 g và $p$ Holm 0,777. Chênh lệch thô giữa loài phản ánh toàn bộ khác biệt trong mẫu, gồm những khác biệt về số đo và thành phần giới tính. [\[7\]](#ref-statsmodels)

<!-- RESULTS eda-groups -->
| Loài | n | TB ± SD (g) | n đực/cái | Chênh (g) | CI 95% (g) |
| --- | ---: | ---: | ---: | ---: | --- |
| Adelie | 116 | 3.689,2 ± 448,3 | 54/59 | 690,8 | [581,6 đến 800,1] |
| Chinstrap | 57 | 3.707,9 ± 385,3 | 26/31 | 416,9 | [239,5 đến 594,2] |
| Gentoo | 100 | 5.094,5 ± 500,9 | 52/46 | 811,6 | [692,1 đến 931,0] |

Table: Khối lượng và chênh lệch trung bình đực − cái trên train. {#tbl-eda-groups}
<!-- END RESULTS -->

Trong từng loài, chênh lệch đực − cái là dương ở cả ba đối chiếu Welch ($p$ Holm lớn nhất là $2{,}00\times10^{-5}$). Các CI ở [bảng khối lượng theo nhóm](#tbl-eda-groups) là CI riêng cho từng chênh lệch. Kiểm định Wald HC3 trên 268 ca có giới tính ghi nhận cho tương tác loài × giới tính có $F(2,262)=6{,}62$, $p=0{,}0016$. Đây là khác biệt thô giữa các nhóm. Các mô hình chính giữ một mức dịch chung theo giới tính để so sánh trên cùng thiết kế cộng tính, nên tương tác là điểm cần kiểm tra thêm nếu có dữ liệu độc lập.

Theo quy tắc $1{,}5\times$ IQR, không có khối lượng nào bị gắn cờ khi gộp train. Trong Chinstrap, ID 313 có khối lượng 4.800 g, cao hơn cận 4.700 g của loài. Cờ IQR phụ thuộc nhóm dùng để tính ngưỡng và giúp chọn quan sát để xem xét. Nhóm giữ các quan sát có nhãn trong lượt huấn luyện chính.

<!-- RESULTS ablation -->
| Bộ đầu vào | MAE TB ± SD (g) | ΔMAE TB (g) |
| --- | ---: | ---: |
| Đủ 5 biến | 225,59 ± 17,19 | 0,00 |
| Chỉ ba số đo | 321,81 ± 11,30 | 96,22 |
| Bỏ chiều dài cánh bơi | 233,90 ± 20,70 | 8,32 |
| Bỏ chiều dài mỏ | 228,17 ± 16,11 | 2,58 |
| Bỏ độ sâu mỏ | 233,39 ± 12,76 | 7,81 |
| Bỏ loài | 284,03 ± 8,51 | 58,44 |
| Bỏ giới tính | 251,93 ± 15,97 | 26,34 |
| Thêm đảo | 227,47 ± 16,45 | 1,88 |
| Thêm năm | 227,44 ± 11,82 | 1,86 |
| Thêm đảo và năm | 229,64 ± 11,18 | 4,05 |

Table: Ablation bằng OLS trên năm fold phát triển chung. {#tbl-ablation}
<!-- END RESULTS -->

Bỏ loài hay giới tính làm MAE CV tăng lần lượt 58,44 và 26,34 g. Bỏ từng số đo cũng làm MAE tăng, ít nhất ở chiều dài mỏ. Thêm đảo hoặc năm cho MAE cao hơn trong phép thử này. Vì đảo gắn với cách các loài xuất hiện trong mẫu và năm có ba mức, nhóm chọn năm đầu vào cho benchmark phát triển. Trong đánh giá lồng nhau và conformal, bộ chọn lặp lại so sánh các tập con của năm biến trên phần được phép huấn luyện. Thiết kế chỉ thử các đầu vào mà người dùng có thể cung cấp trong cùng biểu mẫu.

<!-- PAGE -->

<a id="thiet-ke"></a>

# Thiết kế mô hình

Gọi $x_i$ là ba số đo gốc, $z_i$ là ba số đo đã chuẩn hóa và $d_i$ là vector ba chỉ báo cho Chinstrap, Gentoo và giới tính đực. Mọi mô hình dùng cùng ba biến giả và có hệ số chặn $\beta_0$. Loài và giới tính tạo các mức dịch cộng tính. Ở một cấu hình cho trước, dạng và tham số của phần số đo khác nhau giữa các mô hình. Các lựa chọn dưới đây tập trung vào dự đoán và diễn giải với năm đầu vào đã chốt. [\[4\]](#ref-islp)

## OLS

Mốc bình phương tối thiểu thông thường (ordinary least squares, OLS) dùng dự đoán affine. Hệ số được ước lượng bằng tối thiểu hóa tổng bình phương phần dư (RSS).

$$
\hat y_i=\beta_0+z_i^\top\beta+d_i^\top\gamma,\qquad
\mathrm{RSS}=\sum_{i=1}^{n}(y_i-\hat y_i)^2.
$$

Hệ số chặn là dự đoán cho Adelie cái tại ba trung bình dùng để chuẩn hóa. Mỗi hệ số số đo biểu diễn mức thay đổi dự đoán khi số đo tăng một độ lệch chuẩn train và các đầu vào khác giữ nguyên. Hệ số chỉ báo là chênh lệch với mức tham chiếu trong cùng điều kiện. Một độ dốc cố định giúp đọc kết quả và làm mốc cho kiểm tra độ cong.

Hạng đầy đủ bảo đảm nghiệm hệ số OLS duy nhất. Nếu kỳ vọng sai số có điều kiện theo thiết kế bằng 0, OLS không chệch theo mô hình trung bình tuyến tính đã đặc tả. Phương sai đồng nhất và hiệp phương sai sai số bằng 0 cho công thức phương sai cổ điển. Với sai số chuẩn độc lập, các kiểm định $t/F$ và khoảng cổ điển có phân phối tham chiếu hữu hạn mẫu theo mô hình. Vì dữ liệu quan sát và dạng hàm có thể sai, các diễn giải hệ số là mô tả có điều kiện. [\[4\]](#ref-islp)

## M1 · Hồi quy Ridge

Ridge giữ dạng dự đoán OLS và tối thiểu hóa $\mathrm{RSS}+\alpha(\|\beta\|_2^2+\|\gamma\|_2^2)$. Hệ số chặn được miễn phạt. Chuẩn hóa giúp ba số đo có cùng thang trước khi phạt, còn chỉ báo giữ mã 0/1. Trong hệ tọa độ riêng của thiết kế đã định tâm, Ridge thay mẫu số là trị riêng $s_k^2$ bằng $s_k^2+\alpha$. Điều này hạn chế khuếch đại nhiễu theo hướng mà các cột gần phụ thuộc, đổi một phần độ chệch để giảm phương sai. Tổng chuẩn L2 giảm khi tăng $\alpha$, còn từng hệ số trong hệ tọa độ ban đầu có thể dịch theo cả hai hướng. [\[8\]](#ref-ridge), [\[5\]](#ref-sklearn)

Nhóm thử $\alpha\in\{0{,}01,0{,}1,1,10,100\}$ và chọn $\alpha=0{,}1$ theo MAE trung bình năm fold (225,579 g). Giá trị $0{,}01$ cho 225,585 g. Mức hơn kém này nhỏ so với biến thiên giữa fold.

## M2 · Hồi quy cơ sở B-spline bậc ba

M2 thay $z_i^\top\beta$ bằng $\sum_j\sum_k b_{jk}B_{jk}(x_{ij})$. Các mốc cách đều từ min đến max của mỗi số đo trong phần fit. Bậc ba cho phép uốn cong với độ trơn giữa các đoạn. Với $K$ mốc và bậc ba, biến đổi tạo $K+2$ cơ sở đầy đủ cho mỗi số đo. Vì chúng cộng thành 1, bỏ cơ sở cuối (include_bias=False) để tránh dư thừa với hệ số chặn. CV thử $K\in\{3,4,5,6\}$, chọn $K=3$. Thiết kế có 12 cột spline và ba chỉ báo, hạng 16 khi tính cả chặn trên train. Hệ số fit bằng bình phương tối thiểu. Độ dốc theo mm là tổng có trọng số của các đạo hàm cơ sở, nên $b_{jk}$ riêng lẻ thiếu diễn giải như một độ dốc. Ngoài miền fit, phần spline tương ứng giữ hằng tại biên. [\[4\]](#ref-islp), [\[5\]](#ref-sklearn)

<!-- PAGE -->

## M3 · Spline bậc ba tự nhiên làm mượt cộng tính

M3 dùng $\hat y_i=\beta_0+d_i^\top\gamma+\sum_{j=1}^3 f_j(z_{ij})$. Mỗi $f_j$ được làm mượt trên thang chuẩn hóa của chính số đo. Ba thành phần dùng chung $\lambda$. Hàm mục tiêu cân bằng độ khớp với độ cong theo công thức

$$
\sum_{i=1}^{n}\left[y_i-\beta_0-d_i^\top\gamma-\sum_{j=1}^3 f_j(z_{ij})\right]^2
+\lambda\sum_{j=1}^3\int \{f_j''(t)\}^2\,\mathrm dt .
$$

Hạng tích phân phạt độ cong vì $f_j''$ đo tốc độ thay đổi độ dốc. Khi $\lambda$ tăng, các thành phần tiến gần các hàm affine. Spline bậc ba tự nhiên có đạo hàm bậc hai bằng 0 tại hai đầu miền fit. Khi dự đoán ngoài miền, mã nối tiếp tuyến tại đầu gần nhất. Đây là quy tắc ngoại suy theo mô hình, và các quan sát hiện có chỉ cung cấp bằng chứng trực tiếp trong miền đo. [\[4\]](#ref-islp), [\[9\]](#ref-additive), [\[6\]](#ref-scipy)

### Thuật toán backfitting

Khởi tạo ba hàm ở 0 và phần tuyến tính ở trung bình $y$. Trong một vòng, lần lượt cập nhật từng số đo $j$ trên phần dư riêng

$$
r_i^{(j)}=y_i-\beta_0-d_i^\top\gamma-\sum_{k\ne j}f_k(z_{ik}),
$$

dùng các thành phần đã cập nhật trong vòng hiện tại nếu có. Nếu giá trị $z_{ij}=u$ lặp $m_u$ lần, mã tính trung bình $\bar r_u$ rồi fit spline với trọng số $m_u$. Khi thay nhóm bằng một điểm, phần RSS phụ thuộc hàm vẫn là $m_u(\bar r_u-f_j(u))^2$, vì tổng bình phương quanh $\bar r_u$ không đổi theo spline. Mỗi số đo cần ít nhất năm giá trị phân biệt. [\[9\]](#ref-additive), [\[6\]](#ref-scipy)

Sau mỗi lượt cập nhật, trừ trung bình của spline trên toàn bộ hàng fit, tính cả số lần lặp, để áp đặt $\sum_i f_j(z_{ij})=0$. Khi đã cập nhật cả ba spline, dùng bình phương tối thiểu để cập nhật chặn và ba chỉ báo trên $y_i-\sum_jf_j(z_{ij})$. Ràng buộc định tâm giữ phần mức nền ở chặn và các chỉ báo. Với thiết kế và $\lambda$ cố định, nghiệm hội tụ là bộ làm mượt tuyến tính theo vector $y$ vì các bước cập nhật là phép tuyến tính theo phần dư. Hàm dự đoán vẫn có thể cong theo đầu vào. Lựa chọn $\lambda$ và thời điểm dừng phụ thuộc $y$, nên toán tử của toàn bộ quy trình cũng phụ thuộc vào dữ liệu. [\[9\]](#ref-additive)

### Hội tụ và lựa chọn độ trơn

Một vòng dừng khi mức thay đổi tuyệt đối lớn nhất giữa hai vòng của các giá trị spline đã định tâm và phần tuyến tính trên các hàng fit không quá 0,01 g. Mỗi lần fit có tối đa 300 vòng. Lưới $\lambda$ gồm 0,1 / 1 / 10 / 100 / 300 / 1.000 / 3.000. Chỉ ứng viên hội tụ ở cả năm fold mới được xếp theo MAE. Nếu ứng viên tốt nhất không hội tụ khi fit lại, bộ chọn thử ứng viên hợp lệ kế tiếp.

Lượt chạy lại ghi nhận 245 lượt fit ứng viên cho bộ chọn trên benchmark, năm fold ngoài và proper train. Cả 245 lượt đều hội tụ, lượt dài nhất cần 190 vòng. Benchmark chọn $\lambda=100$, với MAE CV 225,24 g và nghiệm cuối sau 88 vòng ($\Delta=0{,}00954$ g). Lượt fit trên tập huấn luyện riêng (proper train) chọn $\lambda=10$ và dừng sau 103 vòng ($\Delta=0{,}00976$ g). Khi giữ hai giá trị $\lambda$ đã chọn và siết ngưỡng dừng đến $10^{-8}$ g, chênh lệch dự đoán test lớn nhất dưới 0,04 g và mức giảm tương đối của hàm mục tiêu dưới $5\times10^{-9}$. Phép đối chiếu này đánh giá sai số dừng lặp với hai cấu hình đã fit. [\[10\]](#ref-repo)

<!-- PAGE -->

## M4 · Hồi quy Huber

M4 giữ dạng dự đoán affine của OLS. Gọi $r_i=y_i-\hat y_i$, $u_i=r_i/\sigma$ và $\sigma>0$ là thang phần dư được ước lượng đồng thời với các hệ số. Mã dùng mất mát Huber trên phần dư đã chia thang,

$$
\rho_\epsilon(u)=
\begin{cases}
u^2, & |u|\leq\epsilon,\\
2\epsilon |u|-\epsilon^2, & |u|>\epsilon.
\end{cases}
$$

Theo quy ước của thư viện, hàm mục tiêu là $n\sigma+\sigma\sum_i\rho_\epsilon(r_i/\sigma)+\alpha(\|\beta\|_2^2+\|\gamma\|_2^2)$. Vùng bình phương tạo độ nhạy tăng theo phần dư gần 0. Vùng tuyến tính giữ độ lớn đạo hàm theo $r_i$ cố định ở $2\epsilon$ tại một giá trị $\sigma$ cho trước. Phần dư lớn vì thế tác động ít hơn vào tối ưu so với RSS. Các cột đầu vào có đòn bẩy cao vẫn có thể ảnh hưởng đến nghiệm. [\[5\]](#ref-sklearn), [\[11\]](#ref-huber)

Tìm kiếm CV dùng tám giá trị $\epsilon$ (1,1 / 1,2 / 1,35 / 1,5 / 1,75 / 2 / 2,5 / 3) và sáu giá trị $\alpha$ (0 / $10^{-5}$ / $10^{-4}$ / $10^{-3}$ / $10^{-2}$ / $10^{-1}$). Trong 48 cấu hình, $\epsilon=1{,}2$ và $\alpha=0{,}001$ cho MAE CV thấp nhất (225,15 g). Mã cho tối đa 1.000 bước tối ưu và dung sai $10^{-6}$. Lượt fit benchmark dừng sau 23 bước với $\hat\sigma=123{,}70$ g. Ngưỡng chuyển vùng do đó xấp xỉ 148,44 g ở lượt fit này.

Phần dư lớn mô tả sai lệch của một quan sát so với dự đoán. Điểm bất thường có thể nằm ở một biến, ở tổ hợp đầu vào hoặc ở khối lượng trong một nhóm. Điểm có ảnh hưởng được đánh giá qua thay đổi của nghiệm khi bỏ quan sát, hoặc xấp xỉ bằng Cook với OLS. Việc M4 đặt một quan sát vào vùng tuyến tính là thuộc tính của lượt fit và ngưỡng đã chọn.

## Vai trò của năm mô hình

| Mô hình | Dạng dự đoán, mục tiêu | Kiểm soát và cách đọc | Giới hạn chính |
| --- | --- | --- | --- |
| OLS | Affine, RSS | Độ dốc mỗi số đo và độ dịch mỗi mức | Nhạy với đa cộng tuyến và sai dạng hàm |
| M1 | Affine, RSS + phạt L2 | $\alpha$ điều khiển co hệ số | Hệ số có độ chệch do phạt |
| M2 | Cộng B-spline, RSS | $K$ điều khiển số cơ sở, đọc qua đường dự đoán | Đường cong nhạy ở vùng ít mẫu |
| M3 | Cộng spline tự nhiên, RSS + phạt độ cong | $\lambda$ điều khiển độ trơn, đọc qua từng hàm | Cần kiểm tra hội tụ, ngoại suy theo tiếp tuyến |
| M4 | Affine, Huber + phạt L2 | $\epsilon$ và $\alpha$ điều khiển ảnh hưởng và co hệ số | Đòn bẩy lớn có thể vẫn ảnh hưởng |

Table: Thiết kế dùng chung đầu vào, với mục tiêu khác nhau cho từng phép so sánh. {#tbl-design}

<!-- PAGE -->

<a id="phuong-phap"></a>

# Phương pháp thực nghiệm

## Vai trò của mỗi tập dữ liệu

**Benchmark.** Hai mốc hằng dùng trung bình và trung vị của 273 nhãn train. OLS và M1–M4 dùng chung năm đầu vào và cùng 69 ID test theo đúng thứ tự. Chọn cấu hình M1–M4 theo MAE trung bình của năm fold phát triển, sau đó fit lại trên 273 mẫu. Mọi lượt chia K-fold trong thiết kế đều xáo trộn với seed 42. Test được dùng để chấm các predictor sau khi fit.

**CV cấu hình cố định.** Giữ cấu hình thắng trên toàn train, fit lại tiền xử lý và mô hình trong từng fold rồi chấm trên phần còn lại. Với cùng năm fold và chỉ số MAE, điểm này cũng là điểm phát triển của cấu hình thắng. Nó có thể lạc quan do đã tham gia chọn cấu hình. Các phần dùng để fit chồng lấn, nên độ lệch chuẩn mẫu $s$ giữa năm fold được dùng để mô tả mức dao động của kết quả. [\[4\]](#ref-islp)

**CV lồng nhau.** Ở mỗi fold ngoài, OLS chấm bảy bộ biến qua năm fold trong: đủ năm biến, bỏ từng biến và chỉ giữ ba số đo. Bộ có MAE thấp nhất dùng chung cho năm mô hình. Nếu đồng hạng, chọn bộ đứng trước trong lưới. M1–M4 chọn siêu tham số với bộ biến đó, rồi fit lại trên phần huấn luyện ngoài. Fold ngoài giữ riêng chỉ để chấm. [\[12\]](#ref-nested)

**Split conformal.** Dùng seed 42 tách 273 hàng train thành 218 mẫu huấn luyện riêng (proper train) và 55 mẫu hiệu chỉnh (calibration). Chọn biến, chọn cấu hình và fit chỉ dùng 218 mẫu. Phần dư tuyệt đối trên 55 mẫu xác định bán kính quanh dự đoán của chính predictor đó. Cả hai chế độ cùng chấm trên 69 ID, với predictor và sai số tương ứng từng tập huấn luyện. [\[13\]](#ref-conformal)

**Kiểm tra theo thời gian.** Lượt đầu huấn luyện trên năm 2007 và kiểm tra 2008. Lượt sau huấn luyện trên 2007–2008 và kiểm tra năm 2009. Chọn biến, siêu tham số và hiệu chỉnh lặp lại trên các năm được phép huấn luyện. Thiết kế mô phỏng dự đoán cho đợt thu thập kế tiếp bằng dữ liệu trong cùng nghiên cứu. [\[14\]](#ref-blocked)

## Chỉ số và quy tắc so sánh

Với $e_i=y_i-\hat y_i$ trên tập chấm gồm $m$ mẫu và $\bar y$ là trung bình nhãn của chính tập đó,

$$
\mathrm{MAE}=\frac1m\sum_i |e_i|,
\qquad \mathrm{MSE}=\frac1m\sum_i e_i^2,
\qquad \mathrm{RMSE}=\sqrt{\mathrm{MSE}},
\qquad R^2=1-\frac{\sum_i e_i^2}{\sum_i (y_i-\bar y)^2}.
$$

MAE là độ lệch tuyệt đối trung bình theo g. RMSE cũng tính bằng g và phản ánh mạnh hơn những sai số lớn vì bình phương trước khi lấy trung bình. MSE có đơn vị g². $R^2$ so sánh tổng sai số bình phương với mốc dùng trung bình của tập chấm. Trên test, $R^2$ có thể âm khi dự đoán hằng bằng trung bình train do hai trung bình khác nhau. Các chỉ số CV, kể cả RMSE và $R^2$, được tính riêng từng fold và lấy trung bình không trọng số.

## Tái lập thực nghiệm

Mã huấn luyện trung tâm định nghĩa cùng bộ chọn cấu hình cho notebook, so sánh lồng nhau, ứng dụng và bước xuất predictor. Notebook bắt đầu từ kernel sạch, đọc CSV và tái tạo điểm test, hệ số và độ bao phủ. Bản dữ liệu kiểm chứng lưu ID theo tập, dự đoán theo hàng, tham số từng fold, số vòng của M3 và các khoảng. Codex hỗ trợ biên tập báo cáo, đối chiếu kết quả và dàn trang. Lượt tái chạy dùng Python 3.12 cùng các phiên bản đã khóa trong repository, gồm scikit-learn 1.8.0, SciPy 1.16.3 và statsmodels 0.14.6. [\[10\]](#ref-repo)

<!-- PAGE -->

<a id="ket-qua"></a>

# Kết quả và diễn giải

<a id="hieu-nang"></a>

## Hiệu năng dự đoán và bất định của so sánh

<!-- RESULTS benchmark -->
| Mô hình | MAE (g) | MSE (g²) | RMSE (g) | R² |
| --- | ---: | ---: | ---: | ---: |
| Trung bình train | 623,99 | 565.017,30 | 751,68 | −0,0016 |
| Trung vị train | 620,29 | 595.615,94 | 771,76 | −0,0559 |
| OLS | 256,68 | 94.252,10 | 307,01 | 0,8329 |
| M1 | 256,35 | 93.790,88 | 306,25 | 0,8337 |
| M2 | 252,93 | 95.009,74 | 308,24 | 0,8316 |
| M3 | 256,19 | 94.240,19 | 306,99 | 0,8329 |
| M4 | 255,74 | 92.825,88 | 304,67 | 0,8354 |

Table: Hiệu năng trên 69 mẫu kiểm tra, mô hình fit trên 273 mẫu. {#tbl-benchmark}
<!-- END RESULTS -->

So với mốc trung vị, OLS giảm 363,61 g MAE, tương đương 58,6% trên lần chia này. M2 có MAE nhỏ nhất nhưng RMSE lớn nhất trong năm mô hình. Trên 69 cá thể, M2 có bảy sai số tuyệt đối vượt 500 g, OLS có sáu. Sai số lớn nhất của M2 là 678,88 g, còn OLS là 660,53 g. MSE cộng bình phương của từng sai số, nên một mô hình có thể giảm tổng độ lệch tuyệt đối trong khi tăng tổng bình phương độ lệch.

<!-- RESULTS cv -->
| Quy trình | Mô hình | MAE (g) | MSE (g²) | RMSE (g) | R² |
| --- | --- | ---: | ---: | ---: | ---: |
| Cả hai | OLS | 225,59 ± 17,19 | 84.043 ± 11.683 | 289,29 ± 21,08 | 0,8662 ± 0,0228 |
| Cố định | M1 | 225,58 ± 17,15 | 84.035 ± 11.695 | 289,27 ± 21,12 | 0,8662 ± 0,0232 |
| Cố định | M2 | 234,40 ± 24,89 | 88.278 ± 17.200 | 295,87 ± 30,33 | 0,8587 ± 0,0372 |
| Cố định | M3 | 225,24 ± 17,84 | 83.662 ± 11.914 | 288,60 ± 21,61 | 0,8668 ± 0,0235 |
| Cố định | M4 | 225,15 ± 18,34 | 83.378 ± 12.011 | 288,09 ± 21,84 | 0,8675 ± 0,0217 |
| Lồng nhau | M1 | 226,15 ± 15,90 | 84.008 ± 11.611 | 289,23 ± 20,96 | 0,8663 ± 0,0228 |
| Lồng nhau | M2 | 238,95 ± 28,29 | 90.875 ± 18.597 | 300,04 ± 32,61 | 0,8541 ± 0,0409 |
| Lồng nhau | M3 | 228,08 ± 19,47 | 85.032 ± 12.959 | 290,86 ± 23,30 | 0,8645 ± 0,0264 |
| Lồng nhau | M4 | 225,70 ± 17,01 | 83.723 ± 11.462 | 288,76 ± 20,70 | 0,8668 ± 0,0215 |

Table: Trung bình ± độ lệch chuẩn mẫu giữa năm fold ngoài trên tập huấn luyện. {#tbl-cv}
<!-- END RESULTS -->

Bộ chọn giữ đủ năm biến ở cả năm lượt lồng nhau. M2 đạt $238{,}95\pm28{,}29$ g MAE, cao hơn OLS $225{,}59\pm17{,}19$ g. M3 chuyển từ 225,24 sang 228,08 g khi phải chọn lại $\lambda$ trong từng lượt. Các giá trị chọn được là 10, 10, 100, 300 và 10. M1 và M4 có MAE lồng nhau rất gần OLS. Thứ hạng thay đổi giữa CV và test.

<!-- RESULTS bootstrap -->
| Mô hình | ΔMAE (g) | CI percentile 95% (g) |
| --- | ---: | --- |
| M1 | −0,33 | [−1,04 đến 0,42] |
| M2 | −3,75 | [−16,51 đến 8,41] |
| M3 | −0,50 | [−2,61 đến 1,61] |
| M4 | −0,94 | [−6,11 đến 4,49] |

Table: Chênh lệch MAE so với OLS trên cùng mẫu kiểm tra. {#tbl-bootstrap}
<!-- END RESULTS -->

Đặt $\Delta\mathrm{MAE}=\mathrm{MAE}(\mathrm{M}j)-\mathrm{MAE}(\mathrm{OLS})$. Với mỗi lượt bootstrap, nhóm lấy lại 69 ID có hoàn lại và lấy cả hai dự đoán trên từng ID. Như vậy hiệu số giữ được sự ghép cặp theo cá thể. CI lấy phân vị 2,5% và 97,5% của 2.000 lượt với seed 42. Bốn CI riêng lẻ đều chứa 0, nên chưa đủ bằng chứng về hướng cải thiện MAE trong thiết kế này. Đánh giá tương đương sẽ cần biên chênh lệch thực tế được định trước và một thiết kế phù hợp. Bootstrap giữ predictor cố định và dùng lại một tập test, vì thế chưa bao gồm biến thiên do huấn luyện lại hoặc do đổi nguồn dữ liệu. [\[4\]](#ref-islp), [\[6\]](#ref-scipy)

<!-- PAGE -->

<a id="he-so"></a>

## Hệ số và suy luận OLS

Pipeline OLS và mô hình suy luận từ statsmodels sử dụng cùng ma trận thiết kế train, kể cả hệ số chặn. Sai khác dự đoán lớn nhất giữa hai cách tính trên train là $8{,}19\times10^{-12}$ g. Với 273 quan sát và 7 hệ số, $R^2$ train là 0,8800, $R^2$ hiệu chỉnh 0,8773 và sai số chuẩn phần dư $\hat\sigma=\sqrt{\mathrm{RSS}/266}=285{,}23$ g. Hai bảng dùng cùng ước lượng hệ số, nhưng mỗi bảng sử dụng một cách ước lượng phương sai. [\[7\]](#ref-statsmodels)

<!-- RESULTS classical -->
| Hệ số | Ước lượng (g) | SE (g) | t | p | CI 95% (g) |
| -------------- | -------------: | ----------: | ----------: | -----------------: | -------------------------------: |
| Chặn | 3.643,31 | 74,10 | 49,170 | $1{,}58\times 10^{-135}$ | [3.497,42 đến 3.789,20] |
| Cánh bơi | 183,85 | 44,94 | 4,091 | $5{,}71\times 10^{-5}$ | [95,36 đến 272,34] |
| Dài mỏ | 89,52 | 42,02 | 2,130 | 0,0341 | [6,79 đến 172,26] |
| Sâu mỏ | 147,70 | 41,13 | 3,591 | 0,0004 | [66,72 đến 228,68] |
| Chinstrap | −227,57 | 88,63 | −2,568 | 0,0108 | [−402,08 đến −53,07] |
| Gentoo | 1.128,31 | 142,14 | 7,938 | $5{,}77\times 10^{-14}$ | [848,45 đến 1.408,16] |
| Đực | 411,12 | 50,74 | 8,102 | $1{,}97\times 10^{-14}$ | [311,21 đến 511,03] |

Table: OLS với sai số chuẩn cổ điển trên tập huấn luyện. {#tbl-classical}
<!-- END RESULTS -->

<!-- RESULTS hc3 -->
| Hệ số | Ước lượng (g) | SE (g) | t | p | CI 95% (g) |
| -------------- | -------------: | ----------: | ----------: | -----------------: | -------------------------------: |
| Chặn | 3.643,31 | 70,93 | 51,362 | $4{,}37\times 10^{-140}$ | [3.503,64 đến 3.782,97] |
| Cánh bơi | 183,85 | 41,73 | 4,406 | $1{,}53\times 10^{-5}$ | [101,68 đến 266,01] |
| Dài mỏ | 89,52 | 39,05 | 2,292 | 0,0227 | [12,63 đến 166,41] |
| Sâu mỏ | 147,70 | 41,09 | 3,594 | 0,0004 | [66,80 đến 228,61] |
| Chinstrap | −227,57 | 87,65 | −2,596 | 0,0099 | [−400,15 đến −54,99] |
| Gentoo | 1.128,31 | 136,03 | 8,295 | $5{,}49\times 10^{-15}$ | [860,48 đến 1.396,13] |
| Đực | 411,12 | 51,30 | 8,014 | $3{,}51\times 10^{-14}$ | [310,11 đến 512,13] |

Table: OLS với sai số chuẩn HC3 trên tập huấn luyện. {#tbl-hc3}
<!-- END RESULTS -->

Giữ loài, giới tính và hai số đo còn lại cố định, tăng một SD chiều dài cánh bơi gắn với mức tăng 183,85 g. Chia cho SD chuẩn hóa tương ứng cho độ dốc 12,97 g/mm. Tương tự, độ dốc theo chiều dài và độ sâu mỏ là 16,20 và 75,62 g/mm. Mức Gentoo cao hơn Adelie 1.128,31 g trên thiết kế điều chỉnh, và mức đực cao hơn cái 411,12 g. Những tổ hợp số đo giống nhau giữa hai loài có thể hiếm, nên chênh lệch đã điều chỉnh cần được đọc cùng vùng dữ liệu quan sát. Nghiên cứu đọc các hệ số như liên hệ có điều kiện từ dữ liệu quan sát.

**Kiểm định toàn mô hình.** $H_0$ đặt đồng thời sáu hệ số dốc và chỉ báo bằng 0. $H_1$ là ít nhất một hệ số khác 0. Kiểm định cổ điển cho $F(6,266)=325{,}11$, $p=2{,}39\times10^{-119}$. Wald HC3 cho $F(6,266)=369{,}35$, $p=7{,}20\times10^{-126}$. Cả hai cho bằng chứng rằng thiết kế giải thích khối lượng trên train tốt hơn mô hình chỉ có hệ số chặn trong các điều kiện suy luận đã nêu.

**Kiểm định chung cho loài.** $H_0$ đặt hai hệ số Chinstrap và Gentoo bằng 0 khi đã có ba số đo và giới tính. $H_1$ cho phép ít nhất một hệ số loài khác 0. Partial $F(2,266)=65{,}55$ ($p=7{,}16\times10^{-24}$) và Wald HC3 $F(2,266)=80{,}19$ ($p=5{,}56\times10^{-28}$) đều cho bằng chứng về đóng góp chung của loài trong thiết kế. Kiểm định $t$ trong các bảng hỏi riêng từng hệ số có bằng 0 hay không. Các CI hệ số có điều kiện theo mô hình đã đặc tả và chưa hiệu chỉnh cho quá trình chọn biến. [\[4\]](#ref-islp), [\[15\]](#ref-hc3), [\[7\]](#ref-statsmodels)

<!-- PAGE -->

<a id="chan-doan"></a>

## Kiểm tra giả định và ảnh hưởng

![Chẩn đoán OLS trên 273 mẫu train. Phần dư so với giá trị khớp và đường LOWESS (trái). Biểu đồ Q–Q của phần dư student hóa nội bộ và đường tham chiếu chuẩn (phải).](figures/final/ols-diagnostics.png){#fig-ols-diagnostics width=99%}

Đường LOWESS phần dư đi qua các vùng âm và dương theo giá trị khớp. Q–Q khá sát tham chiếu ở phần giữa, với sai khác ở đuôi. Chẩn đoán bằng đồ thị giúp xác định nơi mô hình cần xem xét và được đọc cùng các kiểm định trên chính tập fit.

<!-- RESULTS diagnostics -->
| Kiểm định | Bậc tự do | Thống kê | p |
| --- | --- | ---: | ---: |
| RESET F (HC3) | 2, 264 | 3,408 | 0,0346 |
| Jarque–Bera χ² | 2 | 1,600 | 0,4494 |
| Koenker LM χ² | 6 | 7,631 | 0,2664 |

Table: Kiểm định chẩn đoán trên phần dư OLS của tập huấn luyện. {#tbl-diagnostics}
<!-- END RESULTS -->

**RESET.** Mã thêm bình phương và lập phương của giá trị khớp, kiểm định chung hai hệ số bổ sung bằng $F$ với HC3. $H_0$ đặt hai hệ số bằng 0. $p=0{,}0346$ gợi ý dạng hàm còn thiếu cấu trúc, có thể liên quan đến thành phần cong hoặc tương tác. Kết quả áp dụng cho họ biến bổ sung đã dùng.

**Jarque–Bera.** $H_0$ là phần dư tương thích với độ lệch và độ nhọn của phân phối chuẩn, đánh giá bằng xấp xỉ $\chi^2_2$. $p=0{,}4494$ cho thấy kiểm định chưa phát hiện sai khác qua hai mômen này. Quan sát hai đuôi Q–Q vẫn cần thiết khi dùng PI cổ điển.

**Koenker.** Mã gọi Breusch–Pagan với robust=True, dùng bản LM theo Koenker. $H_0$ là phương sai sai số không đổi theo các biến trong hồi quy phụ. Với $p=0{,}2664$, dữ liệu cho ít bằng chứng chống lại giả thuyết đó qua kiểm định này. HC3 ước lượng phương sai hệ số có tính đến phương sai thay đổi và tăng trọng số điều chỉnh ở điểm có đòn bẩy lớn. Dạng trung bình, phụ thuộc giữa quan sát, lựa chọn mô hình và PI cổ điển vẫn cần giả định riêng. [\[15\]](#ref-hc3), [\[7\]](#ref-statsmodels)

**Đa cộng tuyến và ảnh hưởng.** $\mathrm{VIF}_j=1/(1-R_j^2)$ với $R_j^2$ của hồi quy cột $j$ theo các cột còn lại. VIF của cánh bơi, dài mỏ và sâu mỏ lần lượt là 6,78, 5,93 và 5,68. VIF Gentoo 15,74 tương ứng $R_j^2\approx0{,}936$ trong hồi quy phụ. Chỉ báo Gentoo chia sẻ nhiều thông tin về thiết kế với các số đo. Điều này làm tăng bất định của hệ số riêng, dù khả năng dự đoán chung vẫn có thể tốt. Có sáu điểm vượt đòn bẩy $2(7)/273$, 16 điểm vượt Cook $4/273$ và một điểm có độ lớn phần dư student hóa ngoại bộ vượt 3. Đòn bẩy phản ánh vị trí trong ma trận thiết kế. Cook kết hợp đòn bẩy và sai lệch của quan sát để đánh giá độ nhạy của lượt fit. Các ngưỡng này giúp xác định điểm cần xem lại thông tin đo. [\[4\]](#ref-islp), [\[7\]](#ref-statsmodels)

<!-- PAGE -->

<a id="on-dinh"></a>

## Ridge và Huber dưới góc độ ổn định

### M1 và độ dao động giữa fold

![Đường hệ số Ridge trên thiết kế train đã chuẩn hóa. Nét đứt đánh dấu alpha được chọn. Đọc riêng đường của các số đo (trái) và của các chỉ báo (phải).](figures/final/ridge-path.png){#fig-ridge width=98%}

Ở cấu hình được chọn, hệ số Gentoo giảm từ 1.128,31 xuống 1.103,18 g trong khi hệ số cánh bơi tăng từ 183,85 lên 189,02 g trên cùng thang. Phạt tác động lên toàn bộ vector hệ số và các cột tương quan có thể chia sẻ lại phần đóng góp.

<!-- RESULTS ridge-stability -->
| Mô hình | Cánh bơi | Dài mỏ | Sâu mỏ | Chinstrap | Gentoo | Đực |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| OLS | 14,97 | 28,94 | 18,71 | 60,08 | 72,85 | 15,67 |
| M1 | 14,62 | 28,46 | 18,28 | 58,53 | 69,96 | 15,03 |

Table: Độ lệch chuẩn hệ số qua năm fold (g), quy về cùng thang train. {#tbl-ridge-stability}
<!-- END RESULTS -->

So sánh qua cùng năm fold, nhóm quy đổi hệ số số đo về một SD của toàn train trước khi tính độ lệch chuẩn. Cả sáu SD đều giảm, trong đó Gentoo giảm 2,89 g. Mức giảm dao động nhỏ đi cùng $\Delta$MAE test −0,33 g, CI 95% từ −1,04 đến 0,42 g. Chênh lệch chéo fold cho thấy sự ổn định trong phép thử này. Các ước lượng có chung dữ liệu huấn luyện giữa fold và không tạo thành một kiểm định xác nhận cho độ ổn định trên quần thể khác. [\[8\]](#ref-ridge), [\[10\]](#ref-repo)

### M4 và phép thử bỏ điểm ảnh hưởng

Ba Cook lớn nhất thuộc các ID 324, 9 và 292. ID 169 có phần dư student hóa ngoại bộ lớn nhất về trị tuyệt đối. Nhóm bỏ cùng các ID cho hai mô hình, fit lại tiền xử lý và hệ số với cấu hình giữ cố định, rồi so sánh dự đoán trên 270 hoặc 272 hàng train còn lại. Bảng báo cả mức đổi hệ số lớn nhất, quy về thang SD chung của toàn train và bỏ hệ số chặn.

<!-- RESULTS sensitivity -->
| Kịch bản | ID bỏ | Mô hình | TB \|Δŷ\| (g) | Max \|Δŷ\| (g) | Max \|Δβ\| (g) |
| ---------------------------- | ------------- | ---------- | --------------: | --------------: | --------------: |
| Phần dư student hóa lớn nhất | 169 | OLS | 5,60 | 16,72 | 9,27 |
| Phần dư student hóa lớn nhất | 169 | M4 | 2,02 | 5,93 | 3,80 |
| Ba Cook lớn nhất | 324, 9, 292 | OLS | 13,72 | 45,23 | 47,79 |
| Ba Cook lớn nhất | 324, 9, 292 | M4 | 7,57 | 25,06 | 25,44 |

Table: Độ nhạy khi fit lại cùng cấu hình và bỏ các ID trên train. {#tbl-sensitivity}
<!-- END RESULTS -->

Huber ít đổi dự đoán hơn OLS ở cả hai kịch bản, với mức giảm từ 13,72 xuống 7,57 g khi bỏ ba điểm Cook cao nhất. Có 149/273 phần dư M4 nằm ở vùng tuyến tính của hàm mất mát. Đó là số lượt vượt ngưỡng của mô hình, khác với số điểm được gắn cờ IQR hay Cook. Hai phép bỏ điểm đo độ nhạy trên dữ liệu huấn luyện đã quan sát, dùng điểm ảnh hưởng được xác định bằng OLS. Kết quả test của M4 chưa cho bằng chứng rõ rệt về cải thiện MAE. [\[10\]](#ref-repo)

<!-- PAGE -->

<a id="do-cong"></a>

## Bằng chứng về độ cong ở M2 và M3

![Quan hệ dự đoán có điều kiện khi thay một số đo. Mốc 0 là dự đoán của từng mô hình cho cùng Adelie cái có số đo 190 / 38,5 / 17,9 mm. Dải xanh nhạt là P5–P95 của train và các vạch là vị trí số đo.](figures/final/conditional-effects.png){#fig-splines width=99%}

Mỗi đường trong [hình so sánh spline](#fig-splines) thay một số đo và giữ các đầu vào còn lại tại cùng cá thể tham chiếu. Trục đứng đo mức thay đổi so với dự đoán ở mốc, giúp đối chiếu hình dạng giữa các mô hình có chặn khác nhau. Các vạch phân bố lấy trên toàn train. Một vị trí có nhiều giá trị trên trục vẫn có thể hiếm với loài và hai số đo được cố định.

<!-- RESULTS curvature -->
| Số đo | M2 (g) | M3 (g) |
| --- | ---: | ---: |
| Cánh bơi | 94,65 | 9,53 |
| Dài mỏ | 82,03 | 5,11 |
| Sâu mỏ | 65,61 | 12,70 |

Table: Độ lệch lớn nhất khỏi đường thẳng riêng trong miền P5–P95 của train. {#tbl-curvature}
<!-- END RESULTS -->

Trong miền giữa P5 và P95, độ cong của M2 lớn hơn M3 ở cả ba số đo. Chẳng hạn, độ dốc trung bình theo chiều dài mỏ của M2 thay từ +29,1 g/mm ở đoạn thấp xuống −6,1 g/mm ở đoạn cao. M3 chuyển nhẹ từ +16,9 xuống +14,5 g/mm. Với độ sâu mỏ, độ dốc M2 giảm mạnh dần nhưng còn dương, còn M3 gần với đường OLS. Các đường này diễn tả dạng hàm đã fit. Ở đuôi, mật độ thưa hơn và đổi lựa chọn mốc có thể đổi hình dạng. Ngoài miền, M2 giữ đóng góp hằng ở biên còn M3 nối theo tiếp tuyến. [\[4\]](#ref-islp), [\[10\]](#ref-repo)

Trên train và trong miền fit, kiểm tra ma trận xác nhận không gian cột OLS nằm trong thiết kế M2. Bậc tự do tăng 9, tương ứng ba thành phần phi tuyến bổ sung trên mỗi số đo. $H_0$ của kiểm định lồng nhau đặt chín thành phần bổ sung bằng 0. $F(9,257)=1{,}502$ với $p=0{,}147$ và Wald HC3 $F(9,257)=1{,}596$ với $p=0{,}117$. AIC/BIC lần lượt là 3.093,60/3.118,87 cho OLS và 3.097,61/3.155,36 cho M2 theo cùng quy ước tính trong script. Hai tiêu chí nghiêng về thiết kế đơn giản hơn trên train. [\[4\]](#ref-islp), [\[7\]](#ref-statsmodels), [\[10\]](#ref-repo)

Phân tích bootstrap phần dư dưới mô hình tuyến tính (1.000 lượt) cho các giá trị $p$ thăm dò 0,145, 0,104 và 0,350 theo thứ tự cánh bơi, dài mỏ, sâu mỏ. Cách lấy lại phần dư giả định có thể tái sử dụng chúng trên thiết kế cố định. Kiểm định và tiêu chí trong đoạn này dùng cấu hình M2 đã chọn từ train. Kết quả thiếu bằng chứng mạnh về lợi ích phi tuyến riêng của M2, đồng thời không loại trừ độ cong nhỏ. RESET kiểm tra một họ dạng sai đặc tả khác và không chọn giữa M2 với M3. Nested CV và sai số test bổ sung bằng chứng trực tiếp hơn cho câu hỏi dự đoán. [\[10\]](#ref-repo)

<!-- PAGE -->

<a id="sai-so"></a>

## Phần dư và sai số theo nhóm

![Tập test gồm 69 cá thể. Từ trái sang phải là thực tế–dự đoán OLS (màu loài như hình phân bố), biểu đồ phần dư của OLS/M2/M4 trên cùng các dải và phần dư OLS theo giá trị dự đoán.](figures/final/test-residuals.png){#fig-test width=99%}

Phần dư là thực tế trừ dự đoán. Cả năm mô hình dự đoán cao ở ba cá thể nhẹ nhất (ID 64, 58, 47) và thấp ở ba cá thể nặng nhất (ID 269, 267, 273). Ba sai số tuyệt đối lớn nhất của mỗi mô hình cùng nằm ở ID 178, 109 và 119. Ví dụ, ID 178 có phần dư −660,53 g với OLS và −678,88 g với M2. Các mô hình có cùng đầu vào và dạng cộng tính. Một ID sai nhiều có thể phản ánh nhiễu hoặc tổ hợp đầu vào hiếm.

<!-- RESULTS group-errors -->
| Nhóm | n | OLS | M1 | M2 | M3 | M4 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Adelie | 35 | 262,73 | 262,50 | 263,02 | 264,21 | 261,72 |
| Chinstrap | 11 | 286,24 | 285,68 | 253,10 | 282,42 | 277,96 |
| Gentoo | 23 | 233,35 | 232,96 | 237,51 | 231,43 | 236,03 |
| Cái | 29 | 224,74 | 224,70 | 214,07 | 224,68 | 220,52 |
| Đực | 36 | 278,67 | 278,10 | 279,38 | 277,85 | 280,51 |
| Thiếu giới tính | 4 | 290,36 | 290,10 | 296,66 | 289,63 | 288,16 |

Table: MAE (g) theo từng nhóm trên cùng tập kiểm tra. {#tbl-group-errors}
<!-- END RESULTS -->

MAE của đực cao hơn cái với cả năm mô hình. Bốn mẫu thiếu giới tính được điền theo mode train. OLS dự đoán cao ở cả bốn, với phần dư trung bình −290,36 g. Với cỡ mẫu 4, một quan sát có thể đổi mạnh số liệu nhóm. Chinstrap chỉ có 11 cá thể và MAE cao hơn Gentoo ở cả năm mô hình trên test. Bảng mô tả hai cách phân nhóm chồng lấn của cùng tập test. [\[10\]](#ref-repo)

### Đối chiếu theo năm

<!-- RESULTS temporal -->
| Mô hình | MAE 2008 (g) | Trong PI 95% | MAE 2009 (g) | Trong PI 95% |
| --- | ---: | ---: | ---: | ---: |
| Trung vị | 688,60 | – | 698,11 | – |
| OLS | 254,11 | 107/114 | 225,42 | 111/119 |
| M1 | 251,99 | 104/114 | 226,24 | 110/119 |
| M2 | 255,58 | 112/114 | 236,43 | 111/119 |
| M3 | 253,24 | 109/114 | 228,11 | 111/119 |
| M4 | 253,35 | 104/114 | 227,81 | 110/119 |

Table: Kiểm tra theo năm. Tập năm sau có 114 mẫu (2008) và 119 mẫu (2009). {#tbl-temporal}
<!-- END RESULTS -->

MAE dùng toàn bộ các năm trước để fit. Bộ chọn của lượt 2008 bỏ chiều dài cánh bơi. Lượt 2009 giữ đủ năm biến và OLS có MAE thấp nhất. PI dùng tập hiệu chỉnh riêng của các năm trước. OLS bao phủ 107/114 và 111/119 ở mục tiêu 95%, thấp hơn mức danh nghĩa trong cả hai lượt. Kết quả mô tả chuyển dịch theo năm trong bộ Palmer.

<!-- PAGE -->

<a id="khoang"></a>

## Khoảng tin cậy và khoảng dự đoán

**Khoảng cổ điển của OLS.** CI 95% cho kỳ vọng dùng sai số chuẩn của $\hat y_0$, $s\sqrt{h_0}$, trong đó $h_0=x_0^\top(X^\top X)^{-1}x_0$ với $x_0$ là vector thiết kế mới và $s$ là sai số chuẩn phần dư. PI 95% cho một cá thể dùng $s\sqrt{1+h_0}$ vì cộng thêm phương sai sai số của cá thể chưa quan sát. Cả hai nhân với phân vị $t_{266;0{,}975}$ để lấy nửa bề rộng. PI cổ điển dựa vào dạng trung bình đúng và các giả định về sai số chuẩn, độc lập và đồng nhất phương sai. [\[4\]](#ref-islp), [\[7\]](#ref-statsmodels)

<!-- RESULTS classical-example -->
Với Adelie cái, cánh bơi 190 mm, mỏ dài 38,5 mm và sâu 17,9 mm, OLS fit trên 273 mẫu ước lượng 3.469,93 g. CI 95% của kỳ vọng là [3.402,96 đến 3.536,90] g. PI 95% cho cá thể là [2.904,36 đến 4.035,50] g.
<!-- END RESULTS -->

**Khoảng split conformal.** Bộ chọn trên 218 mẫu giữ đủ năm biến. Với mô hình $\hat f$ đã fit, tính điểm $a_i=|y_i-\hat f(x_i)|$ trên 55 mẫu hiệu chỉnh. Với mức mục tiêu $c$, lấy $q_c=a_{(k)}$ ở hạng $k=\lceil(55+1)c\rceil$ từ dãy $a_i$ tăng dần. Hai hạng là 51 và 54 cho 90% và 95%. Nếu $k$ vượt cỡ tập hiệu chỉnh, bán kính là vô hạn. Khoảng $[\hat f(x)-q_c,\hat f(x)+q_c]$ có bề rộng $2q_c$ cố định theo predictor và mức mục tiêu. M3 dùng $\lambda=10$, M1 dùng $\alpha=0{,}1$, M2 dùng ba mốc và M4 dùng $(\epsilon,\alpha)=(1{,}2,0{,}001)$. [\[13\]](#ref-conformal), [\[10\]](#ref-repo)

<!-- RESULTS intervals -->
| Mô hình | MAE (g) | Trong 90% | Ngoài | Rộng (g) | Trong 95% | Ngoài | Rộng (g) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| OLS | 259,09 | 66/69 (95,7%) | 3 | 1.164,93 | 67/69 (97,1%) | 2 | 1.272,58 |
| M1 | 258,41 | 66/69 (95,7%) | 3 | 1.168,82 | 67/69 (97,1%) | 2 | 1.280,39 |
| M2 | 259,31 | 62/69 (89,9%) | 7 | 1.016,15 | 68/69 (98,6%) | 1 | 1.360,08 |
| M3 | 258,24 | 66/69 (95,7%) | 3 | 1.118,01 | 68/69 (98,6%) | 1 | 1.314,66 |
| M4 | 256,12 | 64/69 (92,8%) | 5 | 1.103,42 | 68/69 (98,6%) | 1 | 1.295,73 |

Table: Khoảng trên test của predictor fit trên 218 mẫu, hiệu chỉnh bằng 55 mẫu. {#tbl-intervals}
<!-- END RESULTS -->

Ở mức 90%, M2 có khoảng hẹp nhất, 1.016,15 g, với 7/69 nằm ngoài. Trong đó có 5/36 cá thể đực, 1/29 cá thể cái và 1/4 cá thể thiếu giới tính. Ở mức 95%, bề rộng của M2 tăng 343,92 g và chỉ có 1/69 nằm ngoài. Một cá thể tương ứng 1,45 điểm phần trăm trên test. Các tỉ lệ này mô tả một lần chia, nên việc vượt mức mục tiêu trên test ở một số mô hình chưa chứng tỏ chúng sẽ duy trì tỉ lệ đó trên dữ liệu mới.

Bảo đảm bao phủ biên của split conformal cần tập hiệu chỉnh và điểm mới trao đổi được, với quy trình dự đoán được cố định độc lập với nhãn hiệu chỉnh. Bao phủ biên lấy trung bình trên dữ liệu ngẫu nhiên. Tỷ lệ của từng loài hoặc cá thể có thể khác. Lượt fit hiện tại tách tập hiệu chỉnh trước cả chọn biến lẫn chọn cấu hình. Tuy vậy, nhóm đã dùng bộ Palmer để phát triển thiết kế và đã xem kết quả trên các ID test. [Bảng khoảng](#tbl-intervals) vì thế ghi bao phủ hồi cứu. Khi đổi năm thu thập, tính trao đổi cũng cần xem xét. [\[13\]](#ref-conformal)

<!-- PAGE -->

<a id="ung-dung"></a>

# Ứng dụng dự đoán

Ứng dụng nhận loài, giới tính, ba số đo và lựa chọn OLS hoặc M1–M4. Notebook và Voilà chạy predictor Python. Bản Web tĩnh dùng cùng tham số đã fit, được xuất từ Python thành JSON cho 10 predictor (năm mô hình, hai chế độ). JavaScript áp dụng tiền xử lý, công thức dự đoán và cận đã xuất ngay trên trình duyệt. M2 dùng cơ sở spline đã fit. M3 dùng các spline, hệ số định tâm và quy tắc tiếp tuyến ở biên. Bản công khai phục vụ các tệp tĩnh, nên thao tác dự đoán không cần máy chủ Python. [\[10\]](#ref-repo)

![Bản Web dựng từ mã audit trong Chromium. Adelie cái với ba số đo 190 / 38,5 / 17,9 mm ở chế độ Khoảng cá thể 95%. Nguồn ảnh trong mục tài liệu tham khảo.](figures/final/web-example.png){#fig-web width=99%}

<!-- RESULTS web-example -->
| Cánh bơi (mm) | Mô hình | Dự đoán (g) | Khoảng (g) |
| ---: | --- | ---: | ---: |
| 190 | OLS | 3.455,1 | [2.818,8 đến 4.091,3] |
| 200 | OLS | 3.580,5 | [2.944,2 đến 4.216,8] |
| 200 | M2 | 3.577,4 | [2.897,3 đến 4.257,4] |

Table: Ba lượt thử ở chế độ Khoảng cá thể, mức mục tiêu 95%. {#tbl-web-example}
<!-- END RESULTS -->

Chọn Adelie cái rồi nhập cánh bơi 190 mm, chiều dài mỏ 38,5 mm và độ sâu mỏ 17,9 mm. Ở chế độ Khoảng cá thể 95%, bấm **Dự đoán** để đọc điểm, hai cận và thống kê test của OLS fit trên 218 mẫu. Tăng cánh bơi lên 200 mm và dự đoán lại để đọc xu hướng khi giữ nguyên bốn đầu vào kia. Chọn M2 trên cùng bộ số đo sẽ đổi cả dự đoán điểm lẫn khoảng. Ở chế độ Benchmark, OLS dùng 273 mẫu và có PI cổ điển, còn M1–M4 trả về dự đoán điểm.

Mục **Kiểm chứng** hiển thị khối lượng thật và cận theo từng ID test, số ngoài khoảng và độ bao phủ theo loài. Biểu đồ **Xu hướng** thay một đầu vào, đánh dấu miền đo theo loài và cảnh báo khi giá trị vượt miền của tập fit đang dùng. Ứng dụng cho tải CSV gồm đầu vào, giá trị dự đoán, loại khoảng và thống kê tương ứng. [Ứng dụng công khai](https://palmer-penguins-lab01.vercel.app/) · [Mã nguồn bản nộp](https://github.com/phuctran33/regression-lab01/tree/audit/lab01-final) · [\[16\]](#ref-photo)

<!-- PAGE -->

<a id="ket-luan"></a>

# Kết luận và hạn chế

## Trả lời câu hỏi nghiên cứu

**Giá trị dự đoán của đầu vào.** Trên 69 cá thể giữ lại, ba số đo, loài và giới tính giúp OLS giảm MAE 363,61 g so với mốc trung vị train. Ablation trên train cho thấy loài và giới tính bổ sung thông tin dự đoán rõ nhất khi đối chiếu từng tập đầu vào. OLS là mốc phù hợp để trình bày độ dốc và mức dịch theo nhóm trong cùng thiết kế, với MAE test 256,68 g và $R^2$ test 0,8329.

**Độ ổn định của hệ số.** Ridge ở $\alpha=0{,}1$ giảm nhẹ SD qua fold cho sáu hệ số, trong đó SD Gentoo giảm từ 72,85 xuống 69,96 g. Độ ổn định thay đổi rõ hơn MAE test, vốn chỉ giảm 0,33 g và có CI chênh lệch chứa 0.

**Đóng góp của độ cong.** M2 tạo độ cong rõ hơn M3 nhưng xếp sau OLS về MAE lồng nhau và RMSE test. Các kiểm định phi tuyến trên train thiếu bằng chứng mạnh rằng thành phần cong của M2 là cần thiết. M3 ở $\lambda=100$ cho đường gần tuyến tính và sai số test rất gần OLS.

**Độ nhạy với quan sát ảnh hưởng.** Huber thay đổi dự đoán ít hơn OLS khi bỏ ba ID có Cook lớn nhất, 7,57 so với 13,72 g trên các hàng train còn lại. Giá trị này gắn với kịch bản đã thử. Ưu thế MAE của Huber chưa rõ rệt qua bootstrap theo cặp.

**Độ bất định ở cấp cá thể.** Bề rộng khoảng conformal trong nghiên cứu vào khoảng 1,02–1,36 kg. Số cá thể ngoài khoảng phụ thuộc predictor và mức mục tiêu. Một dự đoán điểm có sai số tuyệt đối trung bình khoảng 253–257 g trên benchmark, trong khi quyết định ở cấp cá thể cần đọc khoảng và kiểm tra vị trí đầu vào trong dữ liệu.

## Phạm vi suy rộng

Đây là mẫu quan sát từ ba loài, ba đảo và ba năm. Phân chia ngẫu nhiên các hàng đánh giá dự đoán trên dữ liệu cùng nguồn và không kiểm tra chuyển miền sang năm, đảo hay loài khác. Một số nhóm test rất nhỏ. Sai số và độ bao phủ của các nhóm này có thể đổi nhiều khi thêm hoặc bớt một cá thể. Đa cộng tuyến và khác biệt miền số đo giữa các loài làm hệ số riêng kém ổn định và hạn chế giá trị của so sánh tại những tổ hợp hiếm. Các quan hệ đã ước lượng có tính điều chỉnh theo dữ liệu quan sát.

CV lồng nhau và kiểm tra theo năm giữ nhãn của tập chấm ngoài bước chọn và fit trong từng lượt. Các lượt đánh giá vẫn thuộc bộ Palmer, vốn đã được xem khi phát triển. Các kiểm định dạng hàm mang tính thăm dò, còn CI bootstrap phản ánh bất định trên một lần chia. Đánh giá triển vọng cần một đợt thu thập độc lập. Nhóm có thể chốt quy trình từ trước, dành một tập hiệu chỉnh mới và đánh giá theo đợt hoặc địa điểm thu thập.

<!-- PAGE -->

# Tài liệu tham khảo {.unnumbered #tai-lieu}

<a id="ref-brief"></a>

**[1]** *Machine Learning — Lab 01: Linear Regression Project*. Đề bài của học phần, mục 1–5, 3 trang. Tài liệu phát cho nhóm.

<a id="ref-palmer"></a>

**[2]** A. M. Horst, A. P. Hill và K. B. Gorman, *palmerpenguins: Palmer Archipelago (Antarctica) penguin data*, 2020. [DOI 10.5281/zenodo.3960218](https://doi.org/10.5281/zenodo.3960218) · [Tài liệu dữ liệu và CC0](https://allisonhorst.github.io/palmerpenguins/)

<a id="ref-gorman"></a>

**[3]** K. B. Gorman, T. D. Williams và W. R. Fraser, “Ecological sexual dimorphism and environmental variability within a community of Antarctic penguins (genus *Pygoscelis*),” *PLOS ONE*, tập 9, số 3, e90081, 2014. [DOI 10.1371/journal.pone.0090081](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0090081)

<a id="ref-islp"></a>

**[4]** G. James, D. Witten, T. Hastie, R. Tibshirani và J. Taylor, *An Introduction to Statistical Learning with Applications in Python*. Springer, 2023, chương 3 và 5–7. [DOI 10.1007/978-3-031-38747-0](https://link.springer.com/book/10.1007/978-3-031-38747-0)

<a id="ref-sklearn"></a>

**[5]** Scikit-learn, tài liệu phiên bản 1.8. [Linear Models](https://scikit-learn.org/1.8/modules/linear_model.html) · [SplineTransformer](https://scikit-learn.org/1.8/modules/generated/sklearn.preprocessing.SplineTransformer.html) · [OneHotEncoder](https://scikit-learn.org/1.8/modules/generated/sklearn.preprocessing.OneHotEncoder.html)

<a id="ref-scipy"></a>

**[6]** SciPy, tài liệu tham chiếu về nội suy và thống kê. [Spline làm mượt](https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.make_smoothing_spline.html) · [Tương quan Pearson](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html) · [Bootstrap](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html)

<a id="ref-statsmodels"></a>

**[7]** Statsmodels, tài liệu phiên bản 0.14.6 về suy luận hồi quy và kiểm định. [Welch ANOVA](https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.oneway.anova_oneway.html) · [Koenker](https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.diagnostic.het_breuschpagan.html) · [RESET](https://www.statsmodels.org/v0.14.6/generated/statsmodels.stats.diagnostic.linear_reset.html) · [Khoảng OLS](https://www.statsmodels.org/v0.14.6/generated/statsmodels.regression.linear_model.OLSResults.get_prediction.html)

<a id="ref-ridge"></a>

**[8]** A. E. Hoerl và R. W. Kennard, “Ridge regression: biased estimation for nonorthogonal problems,” *Technometrics*, tập 12, số 1, tr. 55–67, 1970. [DOI 10.1080/00401706.1970.10488634](https://doi.org/10.1080/00401706.1970.10488634)

<a id="ref-additive"></a>

**[9]** A. Buja, T. Hastie và R. Tibshirani, “Linear smoothers and additive models,” *The Annals of Statistics*, tập 17, số 2, tr. 453–510, 1989. [DOI 10.1214/aos/1176347115](https://doi.org/10.1214/aos/1176347115)

<a id="ref-repo"></a>

**[10]** Nhóm Lab 01, *Palmer Penguins Regression*, 2026. [Repository và lịch sử triển khai](https://github.com/phuctran33/regression-lab01) · [Bản nghiệm thu trên nhánh audit](https://github.com/phuctran33/regression-lab01/tree/audit/lab01-final) · [Dữ liệu đối chiếu theo fold, cấu hình và ID](https://github.com/phuctran33/regression-lab01/blob/audit/lab01-final/report/comparison.json)

<a id="ref-huber"></a>

**[11]** P. J. Huber, “Robust estimation of a location parameter,” *The Annals of Mathematical Statistics*, tập 35, số 1, tr. 73–101, 1964. [DOI 10.1214/aoms/1177703732](https://doi.org/10.1214/aoms/1177703732)

<a id="ref-nested"></a>

**[12]** S. Varma và R. Simon, “Bias in error estimation when using cross-validation for model selection,” *BMC Bioinformatics*, tập 7, bài 91, 2006. [DOI 10.1186/1471-2105-7-91](https://doi.org/10.1186/1471-2105-7-91)

<a id="ref-conformal"></a>

**[13]** J. Lei, M. G’Sell, A. Rinaldo, R. J. Tibshirani và L. Wasserman, “Distribution-free predictive inference for regression,” *Journal of the American Statistical Association*, tập 113, số 523, tr. 1094–1111, 2018. [DOI 10.1080/01621459.2017.1307116](https://doi.org/10.1080/01621459.2017.1307116)

<a id="ref-blocked"></a>

**[14]** D. R. Roberts và cộng sự, “Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure,” *Ecography*, tập 40, số 8, tr. 913–929, 2017. [DOI 10.1111/ecog.02881](https://doi.org/10.1111/ecog.02881)

<a id="ref-hc3"></a>

**[15]** J. G. MacKinnon và H. White, “Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties,” *Journal of Econometrics*, tập 29, số 3, tr. 305–325, 1985. [DOI 10.1016/0304-4076(85)90158-7](https://doi.org/10.1016/0304-4076(85)90158-7)

<a id="ref-photo"></a>

**[16]** Ảnh giao diện Web đã cắt từ ảnh gốc. C. Michel, Adélie (CC BY 2.0), lwolfartist, Chinstrap (CC BY 2.0) và Andrew Shiva / Wikipedia, Gentoo (CC BY-SA 4.0). [Adélie](https://commons.wikimedia.org/wiki/File:Ad%C3%A9lie_penguin_%2815193636494%29.jpg) · [Chinstrap](https://commons.wikimedia.org/wiki/File:Chinstrap_penguin_half_moon_island_1.17.25_DSC_8717-topaz-rawdenoise.jpg) · [Gentoo](https://commons.wikimedia.org/wiki/File:Brown_Bluff-2016-Tabarin_Peninsula%E2%80%93Gentoo_penguin_(Pygoscelis_papua)_03.jpg)
