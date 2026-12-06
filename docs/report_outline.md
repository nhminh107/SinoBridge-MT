# SinoBridge — Report outline

Khung theo specification v1.3. Điền bằng phương pháp và kết quả thực tế,
sau đó xuất `report.pdf` tại root dự án.

## Introduction

Bài toán Hán cổ sang tiếng Việt, miền lịch sử và câu hỏi so sánh E1/E2.

## Dataset

Nguồn và chính sách dữ liệu; split cố định; đặc điểm văn bản; chất lượng
dóng hàng; preprocessing; dữ liệu bổ sung và provenance nếu có.

## Methods

E1 Fairseq baseline; E2 LLM adaptation; E3 knowledge_v2 nếu thực hiện.
Phân biệt các lựa chọn thực tế với khuyến nghị của đặc tả.

## Experimental Setup

Môi trường, phiên bản, model/revision, khởi tạo, seed, training/decoding
configuration, checkpoint selection, tokenizer và quy trình đánh giá.

## Results

SacreBLEU và chrF++ trên cùng test set, kèm cấu hình/signature và liên kết
artifact. Chỉ điền kết quả đã chạy; giải thích đóng góp của E3 nếu có.

## Error Analysis

Cách chọn 100 câu, quy tắc annotation, tần suất các nhãn, entity/time errors,
ví dụ đối chiếu và phân biệt lỗi dịch với unsupported addition.

## Discussion

Phân tích nguyên nhân khác biệt giữa các hệ thống dựa trên kết quả.

## Limitations

Giới hạn dữ liệu, độ tin cậy annotation, tài nguyên tính toán và đánh giá.

## Conclusion

Kết luận được hỗ trợ bởi thí nghiệm đã chạy và hướng phát triển.

## References

Nguồn dữ liệu, bài báo, model và công cụ đã đọc và kiểm tra.
