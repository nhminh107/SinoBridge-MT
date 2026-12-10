# AI Usage

## Công cụ và phạm vi đã sử dụng

Codex hỗ trợ đọc đặc tả SN08, phân tích dữ liệu và `knowledge.json`, chuyển
các split sang CSV và khởi tạo cấu trúc dự án SinoBridge theo yêu cầu người dùng.

Trong bước khởi tạo này, AI tạo README, cấu trúc thư mục, cấu hình mẫu,
mẫu annotation và khung báo cáo/slides. Chưa tạo pipeline huấn luyện,
chưa huấn luyện mô hình và chưa sinh kết quả thực nghiệm.

## Xác minh đã thực hiện

- Đọc trực tiếp đặc tả và README dataset.
- Các CSV đã được đối chiếu toàn bộ nội dung và thứ tự với file gốc.
- Kiểm tra cấu trúc, JSON cấu hình và đường dẫn dữ liệu của scaffold.

## Cập nhật khi triển khai

Ghi thêm từng lần dùng AI có ảnh hưởng đến code, dữ liệu hoặc báo cáo:

| Công việc | Nội dung AI hỗ trợ | Người phụ trách | Cách kiểm tra thực tế |
| --- | --- | --- | --- |
| Issue #2 | Codex triển khai công cụ gán nhãn HTML/CSS/JavaScript với SQLite, notebook QLoRA, cấu hình E2 và kiểm thử với dữ liệu tự tạo. | ngochai06 | Kiểm thử ghép ID, xuất CSV/JSONL, lưu và mở lại nhãn, đọc split và mask loss. Đã kiểm tra giao diện desktop và di động trên Edge. Đã nạp cấu hình notebook. Huấn luyện, inference và đánh giá trên corpus thật còn chờ dữ liệu bàn giao. |

Nhóm chịu trách nhiệm hiểu code, kiểm tra kết quả và giải thích phương pháp.
Chỉ báo cáo các thí nghiệm thực sự đã chạy; trích dẫn phải được kiểm tra từ nguồn.
