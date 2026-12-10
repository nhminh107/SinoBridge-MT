# Code

| Thư mục | Phạm vi triển khai |
| --- | --- |
| `preprocessing/` | Đọc các split, kiểm tra cặp câu, chuẩn hóa có kiểm soát, chuẩn bị dữ liệu cho từng mô hình |
| `fairseq/` | Huấn luyện và sinh bản dịch E1 bằng Fairseq |
| `llm/` | Chuẩn bị mẫu hướng dẫn, adaptation và inference E2 |
| `knowledge_v2/` | Tích hợp E3 theo code/config chính thức được cấp |
| `evaluation/` | Xuất predictions, tính metrics và tổng hợp error analysis dùng chung |

[Notebook E2](llm_finetuning.ipynb) dùng [cấu hình QLoRA](../configs/E2.yaml)
và mã trong `llm/`. Môi trường GPU Linux cần PyTorch CUDA và
`python -m pip install -r code/llm/requirements.txt`. Mở notebook trong
môi trường riêng tư, điền đường dẫn CSV vào cấu hình và chạy từ trên xuống.
CSV đã xử lý cần các cột `sample_id,cn,vi`; dev và test giữ đủ 510 dòng
đúng thứ tự bàn giao. Cấu hình ban đầu là điểm xuất phát để thử trên dev.
Bước huấn luyện ghi adapter, training log và biểu đồ loss theo run ID.

Công cụ gán nhãn chạy độc lập trên CPU. Xem
[hướng dẫn chạy và xuất kết quả](error_analysis_tool/README.md).

Đặt phần xử lý tái sử dụng ở đây; notebooks gọi lại code này.
Giữ `sample_id` gắn với split và số dòng gốc, kể cả khi có lọc train.
Không dùng riêng `sense_id` làm khóa duy nhất cho knowledge; dùng
`(entry_id, sense_id)` khi nối với canonical entries.
