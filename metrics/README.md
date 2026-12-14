# Metrics

Lưu kết quả theo `<experiment_id>/<run_id>/<split>.json` sau khi inference.
Mỗi kết quả cần ghi:

- Experiment/run ID, split, số cặp và checkpoint.
- File predictions đã chấm và checksum hoặc định danh phiên bản.
- SacreBLEU và chrF++ thực tế, phiên bản thư viện, cấu hình và signature.
- Quy tắc chuẩn hóa và cách thực hiện Moses tokenizer đã được thống nhất.

COMET/xCOMET-lite là tùy chọn và cần kiểm tra coverage theo đặc tả.
Không điền điểm giả hoặc dùng số 0 thay cho thí nghiệm chưa chạy.

Các JSON của E1 dùng `paths_relative_to: "project_root"`. Mọi đường dẫn file
trong các bản ghi này được tính từ thư mục gốc SinoBridge-MT, ví dụ
`predictions/e1_fairseq/baseline1/test.jsonl`, không phụ thuộc thư mục chứa
JSON hay thư mục hiện hành khi đọc. Trường `checkpoint` trỏ đến bộ file của run ghi trong `checkpoint/e1_fairseq/`.

`predictions.sha256` là checksum của JSONL hiện tại;
`predictions.scored_jsonl_sha256` giữ checksum JSONL của lần chấm đã ghi nhận.
`prediction_export` lưu đường dẫn/checksum file `.vi` dùng để xuất JSONL.
Các bản xuất hiện tại đã đối chiếu đủ 510 bản dịch theo thứ tự; nội dung dịch
giữ nguyên và điểm số chưa được tính lại (`scores_recomputed: false`).
