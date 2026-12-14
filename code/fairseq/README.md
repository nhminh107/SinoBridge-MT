# E1 · Dịch Hán cổ sang tiếng Việt bằng Fairseq

Chạy các lệnh từ thư mục gốc repo. Để xuất lại kết quả đã lưu, bắt đầu ở phần 1.
Phần 2 dành cho việc chạy lại mô hình trên Kaggle.

| Run | Notebook | Cấu hình | SentencePiece | Warmup / update freq | Epoch đã chạy / tối đa | SacreBLEU | chrF++ |
| --- | --- | --- | --- | --- | --- | ---: | ---: |
| baseline1 | [B1](fairseq_baseline_notebook.ipynb) | [YAML](../../configs/e1_fairseq/baseline1.yaml) | Unigram 13.433 | 400 / 2 | 20 / 20 | 24.00 | 43.88 |
| baseline2 | [B2](fairseq_baseline2_notebook.ipynb) | [YAML](../../configs/e1_fairseq/baseline2.yaml) | BPE 16.000 | 400 / 2 | 20 / 20 | 5.34 | 25.39 |
| baseline3 | [B3](fairseq_baseline3_notebook.ipynb) | [YAML](../../configs/e1_fairseq/baseline3.yaml) | BPE 16.000 | 4.000 / 1 | 90 / 100 | 36.19 | 54.26 |

Điểm lấy từ [kết quả test đã lưu](../../metrics/e1_fairseq/). Baseline 3 đạt điểm cao nhất
trên cả hai chỉ số. Log ghi nhận checkpoint tốt nhất ở epoch 80, dev loss 9.967
sau 10.797 updates. Huấn luyện dừng ở epoch 90 sau 10 lần đánh giá không cải thiện.
YAML ghi lại cấu hình và kết quả. Notebook khai báo tham số trực tiếp trong từng cell.

## 1. Xuất JSONL từ các bản dịch đã lưu

Dùng Python 3.10 trở lên có PyYAML. Mặc định thư mục dữ liệu là
`../SN08/zh-vi` theo [data.json](../../configs/data.json). Nếu dùng vị trí khác,
đặt `SN08_DATASET_ROOT` hoặc truyền `--dataset-root data/original` khi thư mục đó
chứa bản sao của split gốc trong `test/`.

```bash
python code/fairseq/export_predictions.py
```

Để xuất riêng một run sang thư mục khác, ví dụ

```bash
python code/fairseq/export_predictions.py --run-id baseline3 --output-dir predictions/check
```

[Script](export_predictions.py) đối chiếu checksum test gốc với metric JSON và
checksum `output/<run_id>.vi` với YAML trước khi ghép theo thứ tự 510 dòng.
Giữ nguyên cả bản dịch rỗng. Kết quả mặc định nằm tại
`predictions/e1_fairseq/<run_id>/test.jsonl` theo [schema chung](../../predictions/README.md).
Chạy lại với file giống hệt sẽ giữ nguyên file. Nếu nội dung khác, script dừng để tránh ghi đè.
Chỉ chia sẻ JSONL chứa dữ liệu gốc qua kênh riêng tư được phép.

## 2. Huấn luyện và sinh bản dịch trên Kaggle

1. Tạo dữ liệu v1 theo [DATASET.md](../../DATASET.md). Giữ nguyên thứ tự test.
   Đặt sáu file `{train,dev,test}.{cn,vi}` từ `artifacts/processed/shared/v1/`
   vào thư mục `processed_v1/` của dataset riêng tư. Kiểm tra các đường dẫn
   trong cell dữ liệu của notebook, kể cả các đường dẫn khai báo riêng ở B1.
2. Mở notebook tương ứng trong phiên Kaggle riêng tư, dùng 2 GPU Tesla T4
   như lần chạy đã lưu. Chạy từ đầu trong thư mục làm việc sạch để tránh nạp lại
   checkpoint của run khác. Các cell đầu cài Python 3.10, Fairseq 0.12.2,
   áp dụng bản vá tương thích và kiểm tra nạp lại checkpoint với beam 5.
3. Kiểm tra log preprocess có 17.622 cặp train, 510 dev và 510 test.
   SentencePiece học từ train Hán và Việt. Fairseq dùng từ điển chung,
   kiến trúc `transformer_iwslt_de_en`, seed 42 và chọn checkpoint theo dev loss.
4. Cell cuối dùng beam 5, sắp lại theo ID Fairseq và ghi
   `/kaggle/working/test_predictions.vi`. Đối chiếu SHA-256 với
   `decoding.local_predictions_sha256` trước khi dùng lại hồ sơ run cũ.
   Nếu khác, lưu riêng kết quả mới cùng cấu hình, log và checksum của lần chạy đó.

### Dùng lại checkpoint

Tải bộ file tương ứng từ [Baseline 1](https://drive.google.com/drive/folders/1BzCBoadol3a-li1eokKQ4L6RqfZzm11X),
[Baseline 2](https://drive.google.com/drive/folders/1YBImyabdxVbKAYBfAiIxVfMR1hl_n-lf) hoặc
[Baseline 3](https://drive.google.com/drive/folders/1tv4tzNseeDAyUAYwmmoE508fkzuxfbBD).
Mỗi thư mục gồm `checkpoint_best.pt`, `spm.model` và `dict.shared.txt`.
Đối chiếu SHA-256 của trọng số với `training.checkpoint_sha256` trong YAML.

Đặt `spm.model` và `dict.shared.txt` trong `/kaggle/working/`. Đặt trọng số trong
`checkpoints/` cho B1 hoặc `checkpoints_paper/` cho B2 và B3. Giữ `data-bin/` riêng tư.
Nếu chưa có `data-bin/`, dùng tokenizer đã tải để mã hóa các split đã được cấp
và chạy lại cell Fairseq preprocess với từ điển đã tải.

Để chỉ dịch lại, chạy các cell thiết lập môi trường và đường dẫn dữ liệu.
Khôi phục các file trên dưới `/kaggle/working/` theo cấu trúc gốc.
Khi đã có `data-bin/`, bỏ qua các cell học SentencePiece, preprocess và train. Khởi tạo các biến
sau rồi chạy cell generation cuối cùng với checkpoint tin cậy của nhóm.

```python
import sentencepiece as spm

sp = spm.SentencePieceProcessor(model_file=str(WORK_DIR / "spm.model"))
BIN_DIR = WORK_DIR / "data-bin"
CHECKPOINT_DIR = WORK_DIR / "checkpoints_paper"  # B1 dùng "checkpoints"
```

## 3. Chấm lại mà vẫn giữ metric JSON gốc

Dùng môi trường có SacreBLEU 2.6.0 và sacremoses 0.1.1 như
[requirements-issue3.txt](../../requirements-issue3.txt). Lệnh sau ghi kết quả
vào `predictions/check/metrics/`. Bộ chấm dùng Moses tiếng Việt trước SacreBLEU
và tính chrF++ trên văn bản gốc với `word_order=2`.

```bash
PYTHONPATH=code/evaluation python - <<'PY'
from pathlib import Path
from evaluate import evaluate

for run in ("baseline1", "baseline2", "baseline3"):
    source = Path("predictions/e1_fairseq") / run / "test.jsonl"
    _, result = evaluate(source, "e1_fairseq", run, metrics_dir=Path("predictions/check/metrics"))
    print(run, result["scores"])
PY
```
