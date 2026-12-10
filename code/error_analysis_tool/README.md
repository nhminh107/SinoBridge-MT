# Gán nhãn lỗi bản dịch

Chạy từ thư mục gốc bằng Python 3.12. Giao diện HTML/CSS/JavaScript và
máy chủ Python dùng thư viện chuẩn, hoạt động cục bộ và dùng được khi ngoại tuyến.

```powershell
.\.venv\Scripts\python.exe code/error_analysis_tool/app.py
```

Mở [bàn gán nhãn](http://127.0.0.1:8512). Với Python có sẵn trong PATH,
dùng `python code/error_analysis_tool/app.py`. Có thể thêm `--port 8513` để
chọn cổng khác. Giao diện kết nối với máy chủ này để đọc và lưu nhãn SQLite.

1. Nhập tên người gán nhãn. Hai câu tự tạo xuất hiện sẵn để thử lưu và mở lại.
2. Chọn **Nguồn dữ liệu**, tải các tệp predictions theo [schema chung](../../predictions/README.md) và bấm **Áp dụng**.
   Mỗi tệp chứa một experiment. Công cụ ghép theo ID, kiểm tra câu nguồn và
   reference trên từng ID. Bản dịch rỗng vẫn đánh giá được.
3. Với test đầy đủ, giữ tùy chọn chọn 100 câu và cùng một seed cho cả nhóm.
   Công cụ sắp ID trước khi lấy mẫu bằng Python 3.12. Tải `samples.jsonl`
   để lưu danh sách ID của nhóm. Chọn câu được phân công trong ô tìm kiếm.
4. Chọn một hay nhiều nhãn, nhập ghi chú và bấm **Lưu đánh giá** ở cột
   của từng mô hình trước khi đổi câu. Chỉ dùng `CORRECT` riêng lẻ.
5. Tiến độ nằm tại `error_analysis/annotations/progress.sqlite3` trên máy chạy app.
   Khi mở lại, dùng đúng tên người gán nhãn và nạp lại cùng các predictions.
   Khóa lưu bao gồm nội dung bản dịch và checkpoint để tránh áp nhãn cũ sang
   bản dịch mới. Mỗi thành viên có thể làm việc trên máy riêng.
6. Mở **Xuất đánh giá**, chọn JSONL hoặc CSV rồi tải bản ghi đã lưu theo từng experiment. File xuất
   chỉ chứa công việc của người đang chọn trong danh sách mẫu đang hiển thị.
   Lưu mỗi bản xuất trong thư mục riêng cho người gán nhãn trước khi tổng hợp.
   Chỉ chia sẻ nội bộ các tệp chứa câu nguồn hoặc reference thật.
