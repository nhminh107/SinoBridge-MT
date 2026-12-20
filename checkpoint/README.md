# Checkpoints

Lưu checkpoint theo `<experiment_id>/<run_id>/`, hoặc ghi link lưu trữ có
quyền truy cập phù hợp trong bản ghi thí nghiệm tại `docs/`.

- E1/E3: giữ checkpoint, từ vựng/tokenizer và cấu hình cần để khôi phục mô hình.
- E2: giữ adapter, cấu hình adapter, model nền/revision, tokenizer và prompt.
- Ghi tiêu chí chọn checkpoint trên dev, phiên bản thư viện và cách inference.

[SN08 Checkpoint / E1](https://drive.google.com/drive/folders/1ZFKi9NfDGdJ97f3lacQezenp_oZTmMsK)
chứa ba bộ trọng số, tokenizer và từ điển. Các file `e1_fairseq/baseline{1,2,3}.txt`
trỏ đến từng thư mục. Xem [hướng dẫn khôi phục](../code/fairseq/README.md#dùng-lại-checkpoint).
Git bỏ qua file trọng số.
