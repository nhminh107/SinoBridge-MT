# Báo cáo đồ án

Nguồn: `../../Template`. Giữ bìa, kiểu chữ, hệ màu, header và các hộp nội dung
của mẫu gốc; sửa bảng thông tin bìa để tự co theo bề rộng thực tế.

- Điền thông tin trong nhóm lệnh đầu `main.tex`: tên đề tài, môn, giảng viên,
  sinh viên, lớp, năm học, địa điểm và ngày báo cáo.
- Nếu làm nhóm, có thể dùng `\newcommand{\StudentInfo}{Nguyễn Văn B -- 24xxxxxx\newline Trần Thị C -- 24yyyyyy}`.
- Bìa và lời mở đầu nằm trong `section/cover.tex` và `section/preface.tex`.
- Toàn bộ nội dung sau mục lục nằm trong `section/main-content.tex`, kể cả tài liệu tham khảo và phụ lục.
- Mục lục và số chương cập nhật tự động. Phần đầu dùng số La Mã, nội dung dùng số Ả Rập.
- Thêm chương bằng `\chapter{...}` trong `section/main-content.tex` trước phần tài liệu tham khảo.
- Xem `boxes/boxes.tex` để dùng các môi trường `simplebox`, `notebox`,
  `formulabox`, `definitionbox`, `warningbox` và `codebox`.
- Tài liệu tham khảo dùng `thebibliography` để không cần tệp `.bib` hay chạy BibTeX.
- Giữ `images/khtn.png`; đây là mẫu tham khảo, không khẳng định là biểu mẫu bắt buộc của trường.

```sh
latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```
