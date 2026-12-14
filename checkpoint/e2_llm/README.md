# Adapter Qwen3-8B QLoRA · SN08 v1

[Kaggle Output v7](https://www.kaggle.com/code/chuhai20/sinobridge-e2-qlora-v1-smoke?scriptVersionId=381555563) là bản chạy đủ hai epoch trên 17.622 cặp, dù URL còn chữ `smoke`. Cần tài khoản được phép mở notebook riêng tư. Tải toàn bộ thư mục `SinoBridge-MT/checkpoint/e2_llm/qwen3_8b_qlora_01/adapter/`, gồm trọng số, cấu hình adapter và tokenizer.

Trong thư mục `output` của [notebook](../../code/llm_finetuning.ipynb), đặt hai mục sau trước khi chạy với `TRAIN = False`, `SMOKE = False`.

- `checkpoint/e2_llm/qwen3_8b_qlora_01/adapter/` từ Output v7.
- `logs/e2_llm/qwen3_8b_qlora_01/run.json` từ [log cùng lần chạy](../../logs/e2_llm/qwen3_8b_qlora_01/run.json).

Kiểm tra `adapter_model.safetensors` có 174.655.536 byte và SHA-256 `9e7288dbccb08d1b5fe362584f7beb54d1bfa8e59be00e06bdeaa6ef7223ca95`. Trên PowerShell, dùng `Get-FileHash -Algorithm SHA256 <đường-dẫn-tệp>`. Trên Linux, dùng `sha256sum <đường-dẫn-tệp>`.

Adapter cần model nền `Qwen/Qwen3-8B` tại revision `b968826d9c46dd6066d109eabc6255188de91218`. Cấu hình và prompt phải trùng [E2.yaml](../../configs/E2.yaml). Checkpoint 4406 có dev loss thấp nhất sau hai epoch. [Bản ghi thí nghiệm](../../docs/E2.md) mô tả cách chọn và đánh giá. Ba mô hình zero-shot dùng trực tiếp revision trong [cấu hình benchmark](../../configs/E2_zero_shot.yaml).
