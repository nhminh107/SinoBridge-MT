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

Các bản xuất E1 tại `e1_fairseq/baseline{1,2,3}/test.jsonl` có thêm `run_id`
và `checkpoint_path`. Trường `checkpoint` giữ nguyên link notebook Kaggle
trong `checkpoint/e1_fairseq/baseline{1,2,3}.txt`; `checkpoint_path` chỉ file
được cell generation lựa chọn trong môi trường Kaggle:

- baseline1: `/kaggle/working/checkpoints/checkpoint_best.pt`.
- baseline2/3: `/kaggle/working/checkpoints_paper/checkpoint_best.pt`.

Các link này là nơi lưu notebook/output do người dùng cung cấp; việc xuất
JSONL không xác minh quyền tải hoặc checksum của trọng số trên Kaggle.
`model_name` lấy tên kiến trúc `transformer_iwslt_de_en` từ notebook.
Source/reference lấy từ test gốc; prediction lấy nguyên từng dòng trong
`code/fairseq/output/baseline{1,2,3}.vi`, không chuẩn hóa hoặc sửa bản dịch.

Giữ cùng thứ tự test giữa các thí nghiệm. Không lấy số thứ tự sau khi lọc
train để thay thế ID dòng gốc. Cấu hình và bản ghi run xác định thêm `run_id`.

Predictions chứa source/reference thuộc core dataset nên được loại trừ khỏi
Git và chỉ chia sẻ trong phạm vi được phép.

E2 có bốn bản xuất test v1, mỗi bản 510 dòng. Tệp `E2.jsonl` là bản sao
của `e2_llm/qwen3_8b_qlora_01/test.jsonl` sau khi ghép tham chiếu.
SHA-256 của bản đã chấm là `b7e5aaed72d72cd2ad516d6d9523ba414baa1a75471c4dec8f3d0a984429f7b1`.
Các dòng có thêm `dataset_version` và `dataset_revision`.
Xem [cách xuất và kiểm tra lại](../docs/E2.md).

## Kiểm định cho SN08

Bộ chấm nhận đường dẫn JSONL bất kỳ, gồm cả `predictions/E1.jsonl` và
`predictions/E2.jsonl` theo issue của hai thí nghiệm. Mỗi run cần đủ ID của
split, mỗi ID xuất hiện một lần. `source` và `reference` phải khớp nguyên
văn với split gốc theo ID. Bộ chấm sắp lại theo thứ tự gốc trước khi tính
điểm. `experiment_id`, `model_name` và `checkpoint` thống nhất trong
mỗi file. Bản dịch là một dòng text đã detokenize. Một output rỗng có thể
được ghi bằng chuỗi rỗng để chấm trên toàn split và được đếm riêng trong
metrics. Xem [cách chạy](../metrics/README.md).
