# Báo cáo Lab 01 bằng LaTeX

## Biên dịch

Cài TeX Live đầy đủ hoặc MacTeX với pdfLaTeX, BibTeX, `latexmk` và bộ gói tiếng Việt `vntex`. Chạy lệnh sau từ thư mục gốc bằng Python 3.

~~~bash
python3 -m report.build
~~~

Lệnh tạo [integration.pdf](../integration.pdf) và dọn tệp trung gian. [main.tex](main.tex) nạp nội dung từ `content/`, tài liệu tham khảo từ `ref/references.bib` và hình từ [figures/final](../figures/final/). Build PDF dùng hình và số liệu đã có trong repository.

## Tái lập kết quả và biểu đồ

Cài các phiên bản trong `requirements.txt` vào môi trường Python 3.11 hoặc 3.12. Chạy các lệnh sau từ thư mục gốc. [Danh sách thư viện](../../requirements.txt)

~~~bash
mkdir -p output/report-rebuild
python -m source.analysis.comparison --output output/report-rebuild/comparison.json
python -m source.analysis.m2_week2 --output-dir output/report-rebuild/m2
python -m report.build --refresh \
  --comparison output/report-rebuild/comparison.json \
  --m2-directory output/report-rebuild/m2
~~~

`--refresh` dựng lại biểu đồ vector và cập nhật các bảng đối chiếu của [integration.md](../integration.md). Các bảng LaTeX trong `content/` ghi kết quả đã kiểm của phiên bản `bf95216`. Khi thay dữ liệu hoặc quy trình huấn luyện, đối chiếu lại các bảng, diễn giải và SHA-256 trong `main.tex` trước khi phát hành bản PDF mới.

Ba ảnh trong hai hình ứng dụng lấy từ Chromium trên bản web công khai. Mục 7 trong PDF ghi kịch bản dự đoán, xu hướng và ca kiểm chứng nằm ngoài khoảng. [Bản web](https://palmer-penguins-lab01.vercel.app/) · [Ghi công ảnh và phông](../figures/wildlife/credits.md)

## Mẫu HCMUS

Hoang-Quan Tran là tác giả [HCMUS-report-template trên Overleaf](https://www.overleaf.com/latex/templates/hcmus-report-template/zyrhmsxynwqs). Mã nguồn được lấy từ [repository của tác giả tại 7120b20](https://github.com/khongsomeo/hcmus-unofficial-report-template/tree/7120b2050cb1da31bea2818b306cca5432e1cb76/report), tương ứng với `main.tex` hiển thị trên Overleaf. `hcmus-report-template.sty` và `img/hcmus-logo.png` giữ nguyên byte. [GPL-3.0](LICENSE)

Bản Lab 01 sửa thông tin bìa và nội dung trong `main.tex` và `content/title.tex`. Khổ Letter, lề, cỡ chữ 12 pt, giãn dòng thân bài 1,5, các đường kẻ bìa, header và footer theo mẫu. Danh sách bảng và hình dùng chung một trang. Chú thích, bảng và mục lục dùng giãn dòng gọn hơn để giữ độ dài trong phạm vi đề bài.
