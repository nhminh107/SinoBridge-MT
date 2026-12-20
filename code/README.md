# Code

| Thư mục | Phạm vi triển khai |
| --- | --- |
| `preprocessing/` | Đọc các split, kiểm tra cặp câu, chuẩn hóa có kiểm soát, chuẩn bị dữ liệu cho từng mô hình |
| [`fairseq/`](fairseq/README.md) | Huấn luyện và sinh bản dịch E1 bằng Fairseq |
| `llm/` | Chuẩn bị mẫu hướng dẫn, adaptation và inference E2 |
| `knowledge_v2/` | Tích hợp E3 theo code/config chính thức được cấp |
| `evaluation/` | Xuất predictions, tính metrics và tổng hợp error analysis dùng chung |

[Fine-tuning E2](llm_finetuning.ipynb) dùng [cấu hình QLoRA](../configs/E2.yaml).
[Benchmark zero-shot](llm_benchmark.ipynb) dùng [ba model nền](../configs/E2_zero_shot.yaml).
Cả hai notebook kiểm tra dữ liệu v1, sinh từ câu nguồn rồi ghép tham chiếu
và chấm bằng bộ đánh giá chung. Xem [cách chạy trên Kaggle hoặc Linux,
khôi phục checkpoint và chấm lại trên CPU](../docs/E2.md).

Công cụ gán nhãn chạy độc lập trên CPU. Xem
[hướng dẫn chạy và xuất kết quả](error_analysis_tool/README.md).

Đặt phần xử lý tái sử dụng ở đây; notebooks gọi lại code này.

Các notebook của issue 3 là `data_analysis.ipynb`, `data_preprocessing.ipynb`
và `evaluation.ipynb`. Chúng gọi lại mã trong `preprocessing/` và
`evaluation/`. Xem cách chạy trong [DATASET.md](../DATASET.md).
Giữ `sample_id` gắn với split và số dòng gốc, kể cả khi có lọc train.
Không dùng riêng `sense_id` làm khóa duy nhất cho knowledge; dùng
`(entry_id, sense_id)` khi nối với canonical entries.
