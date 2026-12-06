# Error Analysis

Đặc tả yêu cầu mỗi nhóm phân tích thủ công 100 câu test output.
Dùng `annotation_template.csv` làm mẫu và lưu bản làm việc trong
`annotations/<experiment_id>/<run_id>/` khi có predictions thực tế.
Lưu bảng thống kê và nhận xét trong `summaries/`.

Các nhãn được phép:

- `CORRECT`
- `MISTRANSLATION`
- `OMISSION`
- `UNSUPPORTED_ADDITION`
- `ENTITY_ERROR`
- `NUMBER_OR_TIME_ERROR`
- `OTHER`

Một câu có thể có nhiều nhãn lỗi. Trong CSV, phân cách các nhãn bằng `;`.
Chỉ dùng `CORRECT` khi câu được đánh giá đúng; không ghép với nhãn lỗi.
Phân biệt lỗi dịch, bỏ sót và thông tin tự thêm không có căn cứ từ nguồn.
Thống kê riêng `ENTITY_ERROR` và `NUMBER_OR_TIME_ERROR` cho SN08.

Đề xuất chọn một danh sách 100 `sample_id` dùng chung để đối chiếu E1/E2/E3,
lưu seed và phương pháp chọn. Đặc tả chưa chốt 100 câu tính chung hay mỗi mô
hình; xác nhận phạm vi annotation trước khi báo cáo.

CSV mẫu chỉ có header; chưa có câu được chọn hoặc kết quả được gán nhãn.
