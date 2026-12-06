# Generated artifacts

Dữ liệu CSV hiện có được giữ nguyên ở `data/original/`.

- `processed/e1_fairseq/`: dữ liệu/tokenizer/vocabulary chuẩn bị cho E1.
- `processed/e2_llm/`: dữ liệu hướng dẫn cho adaptation E2.
- `processed/e3_knowledge_v2/`: dữ liệu chuẩn bị cho Fairseq có knowledge.
- `knowledge_variants/`: bản knowledge dẫn xuất nếu có thí nghiệm lọc/chuẩn hóa.

Chưa có artifact thực nghiệm. Không ghi đè các file trong `data/original/`.
Khi xử lý dữ liệu, giữ split, ID dòng gốc, quy tắc biến đổi và provenance.
Không sửa trực tiếp knowledge gốc; mọi biến thể phải có định danh riêng.
Các artifact có chứa nội dung core dataset không được chia sẻ công khai.
