# Configurations

`data.json` mô tả các file dữ liệu hiện có. Mọi đường dẫn được tính từ root
`SinoBridge-MT/`, không phải từ thư mục chứa file cấu hình.

Các file `*.example.json` là mẫu ghi nhận thí nghiệm, chưa được framework nào
nạp để chạy. Điền các lựa chọn chưa xác nhận vào một file cấu hình riêng
trước khi triển khai pipeline. Không coi trường `spec_recommendation` là
model ID đã kiểm chứng hoặc dependency đã cài.

Mỗi lần chạy phải giữ một bản sao cấu hình thực tế cùng phiên bản thư viện,
seed, tham số tiền xử lý, model/revision, checkpoint và decoding configuration.
Cấu hình sau này có thể cần tách theo framework hoặc môi trường runtime.

E1 và E3 dùng điều kiện thực nghiệm tương đương để đo đóng góp của knowledge.
E2 dùng cùng các split và quy trình đánh giá chung. Các lựa chọn model,
hyperparameter và tokenizer còn trống phải được chốt trước khi chạy.
