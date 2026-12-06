# Checkpoints

Lưu checkpoint theo `<experiment_id>/<run_id>/`, hoặc ghi link lưu trữ có
quyền truy cập phù hợp trong bản ghi thí nghiệm tại `docs/`.

- E1/E3: giữ checkpoint, từ vựng/tokenizer và cấu hình cần để khôi phục mô hình.
- E2: giữ adapter, cấu hình adapter, model nền/revision, tokenizer và prompt.
- Ghi tiêu chí chọn checkpoint trên dev, phiên bản thư viện và cách inference.

Weights được loại trừ khỏi Git bằng `.gitignore`. Các thư mục hiện chưa có
checkpoint; không dùng đường dẫn thư mục làm bằng chứng đã huấn luyện.
