# Baseline_1 · Hậu xử lý bản dịch bằng Knowledge_v2

Ngô Gia An · [Issue #9](https://github.com/nhminh107/SinoBridge-MT/issues/9)

Fairseq có thể bỏ sót một âm Hán–Việt hoặc dịch sai một phần tên riêng. Baseline_1 dùng cách đọc trong Knowledge_v2 để đề xuất cách sửa, sau đó dùng chính Fairseq chấm lại từng phương án theo ngữ cảnh. Mô hình giữ nguyên trọng số của [E1 Baseline 3](https://drive.google.com/drive/folders/1tv4tzNseeDAyUAYwmmoE508fkzuxfbBD).

## Quy trình

1. Ghép các cách đọc trong `pronunciation_lookup.pronunciations` với 17.622 cặp train để tìm các cụm 2–4 chữ có cách dịch phù hợp.
2. Dùng Fairseq với beam 5. Trên bản dịch đứng đầu, đề xuất sửa một âm, tên riêng hoặc cụm từ tại vị trí có độ tin cậy thấp.
3. Chấm lại các đề xuất. Cấu hình V6 chọn trên dev yêu cầu xác suất token gốc tối đa 0,25 và mức tăng loss trung bình tối đa 0,15. Mỗi câu nhận tối đa một chỉnh sửa.
4. Khóa cấu hình trước khi chấm test bằng [bộ đánh giá chung](../../evaluation/evaluate.py) với Moses, SacreBLEU và chrF++.

## Kết quả trên 510 câu test

| Phương pháp | SacreBLEU | chrF++ | Câu khác E1 |
|---|---:|---:|---:|
| E1 Baseline 3 | 36,1926 | 54,2585 | 0 |
| [Baseline_1 · V6](../../../metrics/e3_knowledge_v2/Baseline_1/test.json) | 36,2270 | 54,2720 | 55 |
| [Thử nghiệm V8](../../../metrics/e3_knowledge_v2/baseline_1_v8/test.json) | 36,3817 | 54,4842 | 150 |

**V6** là bản bàn giao từ [Kaggle Version 1](https://www.kaggle.com/code/nggiaan/sn08-e3-baseline-1-gia-an?scriptVersionId=384841953). Điểm BLEU tăng 0,0344 so với E1. Khoảng tin cậy 95% từ 5.000 lần bootstrap theo cặp chứa 0, nên chưa thể kết luận mức tăng sẽ duy trì trên dữ liệu mới.

**V8** mở rộng bước chọn trong 5 ứng viên dựa trên độ đồng thuận, độ phủ từ vựng và gợi ý Knowledge. V8 ưu tiên các thay đổi có hỗ trợ từ câu nguồn và giới hạn 150 câu trên 510 theo tiêu chí chọn trên dev. Kết quả được chấm lại từ các ứng viên đã lưu trên tập test từng sử dụng ở các vòng trước. V8 chưa có lần chạy Kaggle độc lập.

## Tái lập trên Kaggle

1. Nhập [notebook V6](E3_Baseline_1.ipynb) hoặc [notebook V8](E3_Baseline_1_V8.ipynb) vào Kaggle ở chế độ riêng tư. Mỗi notebook chứa mã nguồn, kiểm thử và cấu hình cần thiết. Bước 1 khôi phục các tệp này trong môi trường chạy.
2. Bật Internet, chọn GPU T4 và gắn secret `HF_TOKEN` có quyền đọc [SN08 v1](https://huggingface.co/datasets/SinoBridge/sn08-data/tree/24cba0747463a7a47f7ce3e1a0a6314a5a8e1e8f/processed/v1). Nếu Drive giới hạn tải, gắn checkpoint, từ điển, SentencePiece và `knowledge.json` qua Kaggle Input riêng tư. Notebook kiểm tra SHA-256 theo [config.json](config.json).
3. Chọn **Save Version → Save & Run All**. Xem `run.json` và `comparison.csv` trong Output. [Cấu hình V6](../../../configs/e3_knowledge_v2/Baseline_1.yaml) ghi phiên bản thư viện, thông số và mã kiểm tra của tệp dự đoán.
4. Bước 8 của notebook V6 xuất 510 dự đoán từ `baseline_1_v6` với mã bàn giao `Baseline_1`. Giữ tệp dự đoán và bảng rà soát trong phạm vi nhóm được cấp quyền vì có câu nguồn và bản dịch tham chiếu.
