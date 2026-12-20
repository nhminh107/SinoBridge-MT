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

## So sánh E2 và E1 trên SN08 v1

Các JSON E2 ghi `predictions.path` tính từ thư mục gốc của bản xuất,
SHA-256 của JSONL đã ghép, SHA-256 bản thô và ID có xuống dòng được thay
bằng khoảng trắng. Xem [bản ghi E2](../docs/E2.md), [bảng LLM](e2_llm/sn08_v1_llm_comparison.csv)
và [bảng E1–E2](sn08_v1_e1_e2_comparison.csv).

Để tạo lại hai bảng từ các JSON đã lưu, chạy từ thư mục gốc trong Bash.
Bộ chấm từ chối các kết quả khác corpus, split hay giao thức.

```bash
q=metrics/e2_llm/qwen3_8b_qlora_01/test.json
z=metrics/e2_llm/qwen3_8b_zero_shot_01/test.json
g=metrics/e2_llm/gemma2_9b_it_zero_shot_01/test.json
l=metrics/e2_llm/llama31_8b_instruct_zero_shot_01/test.json
e=metrics/e1_fairseq
python code/evaluation/evaluate.py compare "$z" "$g" "$l" "$q" \
  --output artifacts/processed/e2_llm/sn08_v1_llm_comparison.csv
python code/evaluation/evaluate.py compare "$q" "$e/baseline3/test.json" \
  "$e/baseline1/test.json" "$z" "$g" "$e/baseline2/test.json" "$l" \
  --output artifacts/processed/e2_llm/sn08_v1_e1_e2_comparison.csv
```
