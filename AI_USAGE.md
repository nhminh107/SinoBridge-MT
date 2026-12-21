# AI Usage

## Công cụ và phạm vi đã sử dụng

Codex hỗ trợ đọc đặc tả SN08, phân tích dữ liệu và `knowledge.json`, chuyển
các split sang CSV và khởi tạo cấu trúc dự án SinoBridge theo yêu cầu người dùng.

Trong bước khởi tạo này, AI tạo README, cấu trúc thư mục, cấu hình mẫu,
mẫu annotation và khung báo cáo/slides. Chưa tạo pipeline huấn luyện,
chưa huấn luyện mô hình và chưa sinh kết quả thực nghiệm.

## Xác minh đã thực hiện

- Đọc trực tiếp đặc tả và README dataset.
- Các CSV đã được đối chiếu toàn bộ nội dung và thứ tự với file gốc.
- Kiểm tra cấu trúc, JSON cấu hình và đường dẫn dữ liệu của scaffold.

## Cập nhật khi triển khai

Ghi thêm từng lần dùng AI có ảnh hưởng đến code, dữ liệu hoặc báo cáo:

| Công việc | Nội dung AI hỗ trợ | Người phụ trách | Cách kiểm tra thực tế |
| --- | --- | --- | --- |
| [E3 Baseline_1](code/E3/Baseline_1/README.md) · Issue #9 | Codex hỗ trợ viết và kiểm thử mã hậu xử lý bằng Knowledge_v2, chuẩn bị notebook Kaggle và phân tích kết quả. | Ngô Gia An | Đối chiếu 510 dự đoán E1, kiểm tra lựa chọn trên dev và chấm V6 từ lần chạy Kaggle. V8 được chấm lại trên các ứng viên đã lưu. |
| Issue #2 | Codex hỗ trợ triển khai công cụ gán nhãn HTML/CSS/JavaScript với SQLite, notebook QLoRA, cấu hình E2 và kiểm thử với dữ liệu tự tạo. | ngochai06 | Kiểm thử ghép ID, xuất CSV/JSONL, lưu và mở lại nhãn, đọc split và mask loss. Đã kiểm tra giao diện desktop và di động trên Edge. |
| E2 trên SN08 v1 | Codex hỗ trợ cấu hình Kaggle, chạy QLoRA Qwen3-8B, sinh bản dịch và chạy zero-shot Qwen, Gemma, Llama. | ngochai06 | Đối chiếu revision, số cặp, log Trainer, dev loss và SHA-256 của adapter. Kiểm tra đầu vào zero-shot chỉ gồm ID và câu nguồn. |
| Đánh giá E2 | Codex hỗ trợ chuẩn hóa notebook, viết mã ghép tham chiếu sau inference, chấm bằng bộ chấm chung và soạn [phân tích](docs/E2.md). | ngochai06 | Chấm lại 4 × 510 bản dịch thô đã lưu, kiểm tra JSONL theo byte, so điểm và tái lập hai bảng CSV. Kiểm thử CPU và kiểm tra cú pháp notebook. Chưa chạy lại phần GPU sau khi chuẩn hóa mã. |
| E3 Baseline_2 · Issue #9 | Codex hỗ trợ đề xuất và viết mã xếp hạng lại ứng viên Fairseq bằng gợi ý từ Knowledge, đóng gói notebook Kaggle. | ngochai06 | Sau khi Hải chạy notebook trên Kaggle, Codex chấm lại 7 bộ dev và 2 bộ test, đối chiếu 510 bản dịch top-1 với E1, kiểm tra lựa chọn λ, ước lượng khoảng tin cậy bằng bootstrap và cập nhật [báo cáo E3](code/E3/Baseline_2/README.md). |

Nhóm chịu trách nhiệm hiểu code, kiểm tra kết quả và giải thích phương pháp.
Chỉ báo cáo các thí nghiệm thực sự đã chạy; trích dẫn phải được kiểm tra từ nguồn.
