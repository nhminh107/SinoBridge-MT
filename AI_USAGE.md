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
| Issue #2 | Codex hỗ trợ triển khai công cụ gán nhãn HTML/CSS/JavaScript với SQLite, notebook QLoRA, cấu hình E2 và kiểm thử với dữ liệu tự tạo. | ngochai06 | Kiểm thử ghép ID, xuất CSV/JSONL, lưu và mở lại nhãn, đọc split và mask loss. Đã kiểm tra giao diện desktop và di động trên Edge. |
| E2 trên SN08 v1 | Codex hỗ trợ cấu hình Kaggle, chạy QLoRA Qwen3-8B, sinh bản dịch và chạy zero-shot Qwen, Gemma, Llama. | ngochai06 | Đối chiếu revision, số cặp, log Trainer, dev loss và SHA-256 của adapter. Kiểm tra đầu vào zero-shot chỉ gồm ID và câu nguồn. |
| Đánh giá E2 | Codex hỗ trợ chuẩn hóa notebook, viết mã ghép tham chiếu sau inference, chấm bằng bộ chấm chung và soạn [phân tích](docs/E2.md). | ngochai06 | Chấm lại 4 × 510 bản dịch thô đã lưu, kiểm tra JSONL theo byte, so điểm và tái lập hai bảng CSV. Kiểm thử CPU và kiểm tra cú pháp notebook. Chưa chạy lại phần GPU sau khi chuẩn hóa mã. |
| [E3 Baseline_1](code/E3/Baseline_1/README.md) | Codex đề xuất cách sửa âm Hán–Việt, viết mã hậu xử lý và kiểm thử, hỗ trợ soạn tài liệu. | Gia An | Kiểm tra SHA-256 của Knowledge và các tệp mô hình E1. Đối chiếu đủ 510 bản dịch E1 với đầu ra của nhóm. |
| [E3 Baseline_1 V2–V6](code/E3/Baseline_1/RESEARCH.md) | Codex hỗ trợ thiết kế, triển khai và phân tích các biến thể sửa bản dịch. | Gia An | Đánh giá 9 cấu hình V2 và 34 cấu hình V3–V6 trên dev. Khóa lựa chọn V6 trước khi chấm trên tập test dùng chung với V1. Phân tích độ ổn định bằng 5.000 lần bootstrap theo cặp. |
| [E3 Baseline_1 trên Kaggle](code/E3/Baseline_1/E3_Baseline_1.ipynb) | Codex hỗ trợ đóng gói notebook, chạy Version 1 trên Tesla T4 và kiểm tra Output. | Gia An | Cả 10 kiểm thử đều đạt. Đã kiểm tra SHA-256 của lựa chọn trên dev và 6 tệp dự đoán test. Mỗi tệp có đủ 510 câu theo thứ tự ID, không có bản dịch trống. |
| [Chuẩn hóa và so sánh E3](code/E3/Baseline_1/COMPARISON.md) | Codex hỗ trợ xuất cấu hình, chuẩn hóa mã Baseline_1, tạo bảng chấm thủ công và đối chiếu ba phương pháp. | Gia An | Chấm lại 510 câu của E1, Gia An và bản tái lập của Hải. Kiểm tra giao thức và số liệu Minh đã công bố. Bảng 100 câu đang chờ gán nhãn. |
| [E3 Baseline_1 V7](code/E3/Baseline_1/V7.md) | Codex hỗ trợ nghiên cứu chọn lại bản dịch, lập trình mô hình từ vựng, đóng gói notebook và phân tích BLEU. | Gia An | Chọn trong 23 cấu hình dev sau khảo sát, kiểm tra 510 câu test, 2 đối chứng và 5.000 mẫu bootstrap ghép cặp. |
| [E3 Baseline_1 V8](code/E3/Baseline_1/V8.md) | Codex hỗ trợ giới hạn số câu thay đổi, kiểm tra kết quả và chuẩn bị notebook. | Gia An | Thử 16 cấu hình sau khảo sát dev. Chấm lại 510 câu từ ứng viên E1 đã lưu, xác minh từng bản dịch V8 khớp E1 hoặc V7 và kiểm tra bootstrap. |

Nhóm chịu trách nhiệm hiểu code, kiểm tra kết quả và giải thích phương pháp.
Chỉ báo cáo các thí nghiệm thực sự đã chạy; trích dẫn phải được kiểm tra từ nguồn.
