# Metrics

Lưu kết quả theo `<experiment_id>/<run_id>/<split>.json` sau khi inference.
Mỗi kết quả cần ghi:

- Experiment/run ID, split, số cặp và checkpoint.
- File predictions đã chấm và checksum hoặc định danh phiên bản.
- SacreBLEU và chrF++ thực tế, phiên bản thư viện, cấu hình và signature.
- Quy tắc chuẩn hóa và cách thực hiện Moses tokenizer đã được thống nhất.

COMET/xCOMET-lite là tùy chọn và cần kiểm tra coverage theo đặc tả.
Không điền điểm giả hoặc dùng số 0 thay cho thí nghiệm chưa chạy.
Các thư mục hiện chưa có kết quả đánh giá.
