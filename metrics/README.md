# Metrics

Lưu kết quả theo `<experiment_id>/<run_id>/<split>.json` sau khi inference.
Mỗi kết quả cần ghi:

- Experiment/run ID, split, số cặp và checkpoint.
- File predictions đã chấm và checksum hoặc định danh phiên bản.
- SacreBLEU và chrF++ thực tế, phiên bản thư viện, cấu hình và signature.
- Quy tắc chuẩn hóa và cách thực hiện Moses tokenizer đã được thống nhất.

COMET/xCOMET-lite là tùy chọn và cần kiểm tra coverage theo đặc tả.
Không điền điểm giả hoặc dùng số 0 thay cho thí nghiệm chưa chạy.
Các thư mục hiện chưa có kết quả đánh giá.

## Chấm và so sánh cho SN08

Thiết lập môi trường và `SN08_DATASET_ROOT` theo [DATASET.md](../DATASET.md).
Chấm mỗi run sau khi có JSONL chứa bản dịch thực tế.

```bash
python code/evaluation/evaluate.py score predictions/E1.jsonl --experiment-id e1_fairseq --run-id official
python code/evaluation/evaluate.py score predictions/E2.jsonl --experiment-id e2_llm --run-id official
python code/evaluation/evaluate.py compare metrics/e1_fairseq/official/test.json metrics/e2_llm/official/test.json --output metrics/comparison_test.csv
```

Mặc định chấm test. Thêm `--split dev` cho các run chọn cấu hình. Lệnh
`compare` kiểm tra các kết quả có cùng split, checksum của dữ liệu gốc
và protocol trước khi xuất bảng.

BLEU dùng `sacremoses.MosesTokenizer(lang="vi")` cho cả bản dịch và câu
tham chiếu, sau đó dùng SacreBLEU với `tokenize="none"` để chấm chuỗi đã
tokenize. chrF++ chấm chuỗi gốc với `char_order=6`, `word_order=2` và
`beta=2`. Cả hai giữ nguyên hoa/thường. JSON ghi phiên bản thư viện,
cấu hình, signature, số mẫu, checkpoint và SHA-256 của JSONL.
[Sacremoses](https://github.com/hplt-project/sacremoses) · [SacreBLEU](https://github.com/mjpost/sacrebleu).
