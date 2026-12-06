# Code

| Thư mục | Phạm vi triển khai |
| --- | --- |
| `preprocessing/` | Đọc các split, kiểm tra cặp câu, chuẩn hóa có kiểm soát, chuẩn bị dữ liệu cho từng mô hình |
| `fairseq/` | Huấn luyện và sinh bản dịch E1 bằng Fairseq |
| `llm/` | Chuẩn bị mẫu hướng dẫn, adaptation và inference E2 |
| `knowledge_v2/` | Tích hợp E3 theo code/config chính thức được cấp |
| `evaluation/` | Xuất predictions, tính metrics và tổng hợp error analysis dùng chung |

Các thư mục hiện chỉ được giữ bằng `.gitkeep`; chưa có mã huấn luyện.
Đặt phần xử lý tái sử dụng ở đây; notebooks gọi lại code này.
Giữ `sample_id` gắn với split và số dòng gốc, kể cả khi có lọc train.
Không dùng riêng `sense_id` làm khóa duy nhất cho knowledge; dùng
`(entry_id, sense_id)` khi nối với canonical entries.
