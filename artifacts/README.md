# Generated artifacts

Dữ liệu gốc nằm ở thư mục corpus do đồ án cấp.

- `data_analysis/`: thống kê, biểu đồ và danh sách rà soát dữ liệu của issue 3.
- `processed/shared/<version>/`: dữ liệu SN08 dùng chung cho E1/E2, kèm ID dòng gốc, nhật ký thay đổi và manifest.

- `processed/e1_fairseq/`: dữ liệu/tokenizer/vocabulary chuẩn bị cho E1.
- `processed/e2_llm/`: dữ liệu hướng dẫn cho adaptation E2.
- `processed/e3_knowledge_v2/`: dữ liệu chuẩn bị cho Fairseq có knowledge.
- `knowledge_variants/`: bản knowledge dẫn xuất nếu có thí nghiệm lọc/chuẩn hóa.

Xem cách tạo bản dữ liệu và bàn giao trong [DATASET.md](../DATASET.md).
Khi xử lý dữ liệu, giữ split, ID dòng gốc, quy tắc biến đổi và provenance.
Không sửa trực tiếp knowledge gốc; mọi biến thể phải có định danh riêng.
Các artifact có chứa nội dung core dataset không được chia sẻ công khai.
