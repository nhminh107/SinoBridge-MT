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
môi trường riêng tư từ thư mục repo có quyền ghi. Notebook nạp snapshot của
`SinoBridge/sn08-data` theo revision trong cấu hình. Trên máy mới, cung cấp
quyền đọc qua `hf auth login` hoặc biến môi trường `HF_TOKEN`.
Train/dev đọc từ JSONL, test chỉ đọc câu nguồn và ID. Kiểm tra checksum với
manifest trước khi dùng từng split. Để `SMOKE = True` cho lần thử 32/8.
Khi nhóm chốt dữ liệu, chọn revision tương ứng và chạy đầy đủ với `SMOKE = False`.
Bước huấn luyện ghi adapter, training log và biểu đồ loss theo run ID.

Công cụ gán nhãn chạy độc lập trên CPU. Xem
[hướng dẫn chạy và xuất kết quả](error_analysis_tool/README.md).

Đặt phần xử lý tái sử dụng ở đây; notebooks gọi lại code này.

Các notebook của issue 3 là `data_analysis.ipynb`, `data_preprocessing.ipynb`
và `evaluation.ipynb`. Chúng gọi lại mã trong `preprocessing/` và
`evaluation/`. Xem cách chạy trong [DATASET.md](../DATASET.md).
Giữ `sample_id` gắn với split và số dòng gốc, kể cả khi có lọc train.
Không dùng riêng `sense_id` làm khóa duy nhất cho knowledge; dùng
`(entry_id, sense_id)` khi nối với canonical entries.
