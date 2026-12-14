# Checkpoints

Lưu checkpoint theo `<experiment_id>/<run_id>/`, hoặc ghi link lưu trữ có
quyền truy cập phù hợp trong bản ghi thí nghiệm tại `docs/`.

- E1/E3: giữ checkpoint, từ vựng/tokenizer và cấu hình cần để khôi phục mô hình.
- E2: giữ adapter, cấu hình adapter, model nền/revision, tokenizer và prompt.
- Ghi tiêu chí chọn checkpoint trên dev, phiên bản thư viện và cách inference.

Weights được loại trừ khỏi Git bằng `.gitignore`. Xem [liên kết E1](e1_fairseq/)
và [hướng dẫn tải, kiểm tra và nạp adapter E2](e2_llm/README.md).
