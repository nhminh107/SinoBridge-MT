# Dữ liệu Hán–Việt cho SN08

SN08 dịch Hán cổ sang tiếng Việt trên *Đại Việt Sử ký toàn thư*. Nguồn là sáu tệp song song UTF-8 được cấp cho đồ án, với mỗi cặp được ghép theo số dòng của hai tệp cùng split. [Cấu hình dữ liệu](configs/data.json) ghi đúng tên tệp và số lượng kỳ vọng. Giữ các tệp gốc ở nơi tải về hoặc thư mục riêng của nhóm. Dữ liệu, bản dịch và các danh sách chứa câu gốc chỉ lưu ở nơi nhóm được phép truy cập.

## Kết quả khảo sát

| Split | Cặp gốc | Cặp sau xử lý v1 | Vocab Hán | Vocab Việt | Độ dài Hán trung vị / p95 | Độ dài Việt trung vị / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 19.218 | 17.622 | 5.385 | 3.607 | 15 / 44 | 17 / 49 |
| Dev | 510 | 510 | 1.771 | 1.641 | 14,5 / 38 | 17 / 46 |
| Test | 510 | 510 | 1.789 | 1.660 | 14,5 / 42,1 | 17 / 49 |

Thống kê vocab và độ dài lấy từ dữ liệu gốc sau NFC và chuẩn hóa khoảng trắng để đếm. Vocab Hán đếm code point khác khoảng trắng. Vocab Việt đếm token tách bằng khoảng trắng, thường là âm tiết. Cặp dài nhất theo từng phía trong train có 196 code point Hán và 199 token Việt.

- Không có ô rỗng ở cả ba split. Train có 1.596 dòng dư khi đếm cặp trùng chính xác. Dev và test không có cặp trùng trong split.
- Đối chiếu cả ba tổ hợp split cho thấy 0 cặp, 0 câu nguồn và 0 câu đích trùng sau NFC và chuẩn hóa khoảng trắng. Phép kiểm tra này đo trùng chuỗi. Các đoạn tương đồng một phần hoặc diễn đạt tương đương vẫn có thể xuất hiện.
- Một dòng Hán trong train thay đổi dưới NFC. Phía Hán chứa code point thuộc vùng sử dụng riêng với 1.529 lượt trong train, 35 trong dev và 30 trong test. Train cũng có 7 lượt ký tự thay thế U+FFFD trên 6 cặp duy nhất. v1 giữ các ký tự này để nhóm xác minh theo ngữ cảnh và tài liệu gốc.
- Có 660 cặp train duy nhất được gắn cờ. Trong đó 582 cặp lệch tỷ lệ độ dài, 76 cặp có cùng câu nguồn với nhiều câu đích, 6 cặp có U+FFFD. Một cặp có thể nhận nhiều cờ. Độ lệch được đo bằng log của tỷ lệ `(độ dài Việt + 1) / (độ dài Hán + 1)` quanh trung vị train, với ngưỡng lớn hơn giữa `log(2)` và `3,5 × 1,4826 × MAD`. Các cờ giúp chọn mẫu để đọc đối chiếu.

## Quy tắc xuất v1

Chỉ xử lý train. Chuẩn hóa NFC và thu gọn khoảng trắng, bỏ cặp rỗng, giữ lần xuất hiện đầu của mỗi cặp trùng và loại bản sao cặp train nếu trùng cả hai phía với dev hoặc test. Lần chạy v1 bỏ 1.596 dòng trùng và chuẩn hóa một dòng. Các nghi vấn alignment đưa vào danh sách rà soát. Dev và test giữ nguyên câu, thứ tự và số mẫu. Tệp văn bản xuất dùng LF, trong khi các tệp gốc dùng CRLF.

Mỗi bản ghi JSONL có `sample_id`, `source` và `reference`. ID dùng tên split và số dòng gốc, ví dụ `train_000001`. ID trong train có thể có khoảng trống sau khi lọc. Manifest lưu SHA-256 của từng tệp đầu vào và đầu ra, số lượng, chính sách làm sạch và định danh CSV review nếu có. Một phiên bản đã xuất có thể tái lập với cùng nội dung. Thay đổi nội dung cần tên phiên bản mới.

## Tạo lại dữ liệu và thống kê

Chạy từ thư mục gốc của repo. Thay đường dẫn bằng thư mục `zh-vi` đã được cấp trên máy của bạn.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-issue3.txt
export SN08_DATASET_ROOT="$HOME/Downloads/CH-K35/zh-vi"
python code/preprocessing/analyze.py
python code/preprocessing/dataset.py --version v1
```

Ba notebook nằm trong [code](code/README.md). Mở bằng kernel dùng môi trường vừa cài và truyền `SN08_DATASET_ROOT` cho kernel hoặc đặt `DATASET_ROOT` trong notebook.

| Đầu ra cục bộ | Cách dùng |
| --- | --- |
| `artifacts/data_analysis/statistics.json` | Thống kê đầy đủ, kiểm tra Unicode, giao giữa split và checksum nguồn |
| `artifacts/data_analysis/length_distribution.png` | Phân bố độ dài từng phía, theo phần trăm mỗi split trên trục log |
| `artifacts/data_analysis/alignment_candidates.csv` | Danh sách đầy đủ các cặp train cần cân nhắc rà soát |
| `artifacts/processed/shared/v1/{train,dev,test}.jsonl` | Schema chung cho E2 và các pipeline khác |
| `artifacts/processed/shared/v1/{train,dev,test}.{cn,vi,ids}` | File cùng thứ tự cho E1. Ghép kết quả inference với `.ids` tương ứng |
| `artifacts/processed/shared/v1/manifest.json`, `train_changes.jsonl` | Provenance và quyết định xử lý theo ID |

E1 và E2 dùng cùng phiên bản dữ liệu. E1 học tokenizer từ cặp `train.cn` và `train.vi`. E2 dùng `source` và `reference` trong `train.jsonl` để chuẩn bị instruction data. Dùng dev để chọn mô hình. Với test, mô hình chỉ nhận `source`. Gắn `reference` vào file bàn giao sau inference để bộ chấm đối chiếu. [Hợp đồng JSONL](predictions/README.md).

## Rà soát theo issue 5

Đợt đầu chọn 40 cặp có tín hiệu mạnh nhất, ưu tiên các cặp chứa U+FFFD, rồi đến số cờ và độ lệch tỷ lệ độ dài. Hai file `review_fairseq.csv` và `review_llm.csv` có 20 cặp mỗi file, chia xen kẽ từ cùng danh sách ưu tiên và giao lần lượt cho người phụ trách E1 và E2. Các cặp còn lại vẫn có trong danh sách đầy đủ.

Sao chép file giao việc trước khi điền. Giữ nguyên `sample_id`, điền `status` và `notes`. Dùng `KEEP`, `FIX`, `REMOVE` hoặc `UNCERTAIN`. Với `FIX`, điền nội dung thay thế vào `source` hoặc `reference`. Nội dung để đối chiếu nằm trong `original_source` và `original_reference`. Tổng hợp các dòng đã rà vào một CSV với một header. `KEEP` và `UNCERTAIN` giữ mẫu theo quy tắc làm sạch thường lệ. Các quyết định chỉ áp dụng cho ID train.

Khi `FIX` thay nội dung một phía của cặp câu, pipeline đối chiếu nội dung mới với cùng phía trong dev và test sau NFC và chuẩn hóa khoảng trắng. Nếu trùng, lệnh dừng trước khi xuất phiên bản và báo `sample_id`, trường và split để nhóm rà lại quyết định. Manifest của bản có CSV review ghi `review_policy`.

```bash
python code/preprocessing/dataset.py --version v2 --review artifacts/data_analysis/review_decisions.csv
```

Đối chiếu thống kê và manifest của v2 trước khi bàn giao phiên bản mới. [Issue 5](https://github.com/nhminh107/SinoBridge-MT/issues/5).
