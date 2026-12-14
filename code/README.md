# Code

| Thư mục | Phạm vi triển khai |
| --- | --- |
| `preprocessing/` | Đọc các split, kiểm tra cặp câu, chuẩn hóa có kiểm soát, chuẩn bị dữ liệu cho từng mô hình |
| [`fairseq/`](fairseq/README.md) | Huấn luyện và sinh bản dịch E1 bằng Fairseq |
| `llm/` | Chuẩn bị mẫu hướng dẫn, adaptation và inference E2 |
| `knowledge_v2/` | Tích hợp E3 theo code/config chính thức được cấp |
| `evaluation/` | Xuất predictions, tính metrics và tổng hợp error analysis dùng chung |

Các notebook của issue 3 là `data_analysis.ipynb`, `data_preprocessing.ipynb`
và `evaluation.ipynb`. Chúng gọi lại mã trong `preprocessing/` và
`evaluation/`. Xem cách chạy trong [DATASET.md](../DATASET.md).
Giữ `sample_id` gắn với split và số dòng gốc, kể cả khi có lọc train.
Không dùng riêng `sense_id` làm khóa duy nhất cho knowledge; dùng
`(entry_id, sense_id)` khi nối với canonical entries.
