# Predictions

Lưu bản dịch theo `<experiment_id>/<run_id>/<split>.jsonl`.
Mỗi dòng là một JSON object có đủ các trường bắt buộc:

| Trường | Nội dung |
| --- | --- |
| `sample_id` | ID ổn định theo split và số dòng gốc, ví dụ `test_000001` |
| `source` | Câu Hán gốc |
| `reference` | Câu Việt tham chiếu đúng split |
| `prediction` | Bản dịch thực sự sinh từ mô hình |
| `experiment_id` | `e1_fairseq`, `e2_llm` hoặc `e3_knowledge_v2` |
| `model_name` | Tên kiến trúc/model repository thực tế |
| `checkpoint` | Đường dẫn hoặc định danh checkpoint thực tế |

Giữ cùng thứ tự test giữa các thí nghiệm. Không lấy số thứ tự sau khi lọc
train để thay thế ID dòng gốc. Cấu hình và bản ghi run xác định thêm `run_id`.

Predictions chứa source/reference thuộc core dataset nên được loại trừ khỏi
Git; chỉ chia sẻ trong phạm vi được phép. Chưa có predictions thực nghiệm.

## Kiểm định cho SN08

Bộ chấm nhận đường dẫn JSONL bất kỳ, gồm cả `predictions/E1.jsonl` và
`predictions/E2.jsonl` theo issue của hai thí nghiệm. Mỗi run cần đủ ID của
split, mỗi ID xuất hiện một lần. `source` và `reference` phải khớp nguyên
văn với split gốc theo ID. Bộ chấm sắp lại theo thứ tự gốc trước khi tính
điểm. `experiment_id`, `model_name` và `checkpoint` thống nhất trong
mỗi file. Bản dịch là một dòng text đã detokenize. Một output rỗng có thể
được ghi bằng chuỗi rỗng để chấm trên toàn split và được đếm riêng trong
metrics. Xem [cách chạy](../metrics/README.md).
