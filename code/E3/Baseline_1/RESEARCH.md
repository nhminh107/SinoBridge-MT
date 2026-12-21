# E3 Baseline_1 · Thử nghiệm sửa bản dịch với Knowledge_v2

**Câu hỏi.** Liệu tra cứu cả cụm chữ và xét độ tự tin của Fairseq có giúp sửa được nhiều câu hơn mà vẫn giữ chất lượng dịch? V1 chỉ thay đổi 5 câu trên test. V6 thay đổi 55 câu và đạt mức tăng nhỏ trên cả hai thước đo. Chưa có bằng chứng chắc chắn rằng V6 dịch tốt hơn E1 trên dữ liệu mới.

Bản bàn giao dùng mã [Baseline_1](../../../metrics/e3_knowledge_v2/Baseline_1/test.json) cho V6. Xem [đối chiếu với Hải và Minh](COMPARISON.md) để so sánh ba cách dùng Knowledge trên cùng tập test.

[Nghiên cứu V7](V7.md) mở rộng thí nghiệm sang bước chọn lại bản dịch từ 5 ứng viên. Phần dưới giữ kết quả V1–V6 làm mốc.

## So sánh trên SN08 v1

Bảng dùng kết quả [Kaggle Version 1](https://www.kaggle.com/code/nggiaan/sn08-e3-baseline-1-gia-an?scriptVersionId=384841953) ngày 19/12/2026 trên Tesla T4. Các phương án dùng chung checkpoint E1 Baseline 3, beam 5, 510 câu dev và 510 câu test. Mỗi điểm là điểm toàn tập. Chênh lệch tính từ giá trị chưa làm tròn so với E1, đơn vị điểm.

| Cấu hình | BLEU dev | BLEU test | Δ BLEU test | chrF++ test | Câu test đổi |
|---|---:|---:|---:|---:|---:|
| E1 Baseline 3 | 36,3113 | 36,1926 | — | 54,2585 | 0 |
| V1 · sửa một âm có mốc | 36,3582 | 36,2127 | +0,0201 | 54,2607 | 5 |
| V2 · tần suất cụm lân cận | 36,3424 | — | — | — | — |
| V3 · thực thể theo mẫu | 36,4345 | 36,1792 | −0,0134 | 54,2379 | 10 |
| V4 · cụm 2–4 chữ | 36,4385 | 36,1770 | −0,0156 | 54,2663 | 51 |
| V5 · độ tự tin khi sửa một âm | 36,3946 | **36,2356** | +0,0430 | 54,2644 | 25 |
| **V6 · kết hợp, chọn trên dev** | **36,5474** | 36,2270 | +0,0344 | **54,2720** | 55 |

V2 dừng ở dev vì BLEU thấp hơn V1. Với V3–V6, chọn riêng một cấu hình cho mỗi hướng theo SacreBLEU dev, sau đó chrF++ rồi ưu tiên ít thay đổi. So sánh bốn cấu hình đó với V1 trên dev. [Quyết định chọn V6](../../../metrics/e3_knowledge_v2/baseline_1_research/dev_selection.json) được notebook lưu vào `dev_selection.json` và kiểm tra bằng SHA-256 trước khi tải tham chiếu test. V5 có BLEU test cao nhất trong các biến thể của Baseline_1 nhưng không dùng kết quả đó để đổi lựa chọn.

## Từ câu nguồn đến bản dịch

1. Giữ nguyên đầu ra đầu tiên của Fairseq. Mã dùng SHA-256 để kiểm tra model, tokenizer, từ điển, Knowledge, dữ liệu train và hai bản dịch gốc. Không cập nhật trọng số.
2. [Tạo đề xuất](candidates.py) từ các âm trong `pronunciation_lookup.pronunciations` và 17.622 cặp train. Với mỗi cụm 2–4 chữ, đếm các chuỗi tiếng Việt liên tiếp có âm phù hợp theo đúng thứ tự. Mỗi cặp câu đóng góp tối đa một lần cho mỗi cách đọc. Bỏ đồng hạng. Tỷ lệ hỗ trợ là số câu có cách đọc thắng chia cho số câu chứa cụm nguồn. Nếu không có mục đủ rõ cho tên ngắn, có thể ghép âm từng chữ và dùng tỷ lệ thấp nhất của các chữ, đặt số lần hỗ trợ cụm bằng 0.
3. So khớp với bản dịch để đề xuất thay một âm, thay tối đa hai âm với cụm bốn chữ, hoặc chèn một âm còn thiếu. Cần có âm chung xuất hiện duy nhất trong câu dịch. Bỏ qua cụm đích đã có và đề xuất sinh token lạ. V3–V6 mỗi câu chỉ nhận tối đa một phương án sửa. Mô hình có thể giữ nguyên câu gốc.
4. [Tính xác suất](confidence.py) bằng cách cho Transformer đọc câu nguồn và lần lượt các token đích phía trước của từng ứng viên. Tính xác suất của token gốc tại điểm khác biệt đầu tiên. Mức phạt là log xác suất trung bình mỗi token của câu gốc trừ giá trị tương ứng của câu sửa, gồm EOS. Giá trị dương nghĩa là Fairseq ít ủng hộ câu sửa hơn.
5. [Chọn và chấm](research.py) sau khi cố định bản dịch. Bộ chấm dùng cùng Moses, SacreBLEU và chrF++ như E1. Bản tham chiếu dev/test chỉ đi vào bước đánh giá.

| Hướng | Cách thử | Cấu hình thắng trên dev |
|---|---|---|
| V2 | 3 cách đề xuất từ V1 × 3 ngưỡng tăng tổng log(1 + tần suất) của cụm 2 và 3 từ trên train | pair, tỷ lệ 0,30, mức tăng > 0 |
| V3 | 8 cấu hình lọc theo chữ đầu có thể là họ hoặc chữ cuối có thể chỉ địa danh, tước vị, chức danh | Tỷ lệ ≥ 0,80, cho phép ghép âm dự phòng, không chèn |
| V4 | 8 cấu hình cho mọi cụm, ưu tiên nhiều âm khớp, tỷ lệ rồi số lần hỗ trợ | Ít nhất 2 lần, tỷ lệ ≥ 0,45, cho phép chèn |
| V5 | 9 cấu hình cho sửa từng âm dựa trên mốc của V1, ưu tiên ít bị phạt | Xác suất ≤ 0,25, mức phạt ≤ 0,075 |
| V6 | 9 cấu hình kết hợp đề xuất từng âm, thực thể và cụm. Tối đa hóa −mức phạt cộng 0,05 × tỷ lệ nếu cụm được hỗ trợ ít nhất 2 lần | Xác suất ≤ 0,25, mức phạt ≤ 0,15 |

V3 dùng danh sách họ và hậu tố thủ công nên có thể nhận nhầm danh từ thường. V4 có thể chèn âm không phù hợp khi hai chữ có cách đọc đúng nhưng mang nghĩa khác trong câu. V5 và V6 dùng xác suất mô hình làm tín hiệu, không coi xác suất là độ đúng nghĩa đã được hiệu chỉnh.

## Kiểm tra độ ổn định

[Bootstrap theo cặp](../../../metrics/e3_knowledge_v2/baseline_1_research/stability.json) lấy lại 510 chỉ số câu có hoàn lại, dùng cùng chỉ số cho E1 và các biến thể. Lặp 5.000 lần, seed 42, tính lại BLEU toàn tập mỗi lần. Khoảng phân vị 95% của chênh lệch V6 so với E1 là **[−0,0969, +0,1741]**. V5 có khoảng **[−0,0243, +0,1394]**. Cả hai chứa 0.

Khi lần lượt hoàn tác từng thay đổi và giữ đủ 510 câu, mức tăng nhỏ nhất còn lại của V6 là +0,0008 BLEU, của V5 là +0,0139. Với V1, mức thấp nhất là −0,0090. V5 và V6 ít phụ thuộc vào một thay đổi duy nhất hơn V1 theo kiểm tra này.

Trong các bản dịch riêng tư của V6, `test_000109` khôi phục một địa danh khớp tham chiếu, `test_000383` bổ sung một âm trong tên cơ quan. Ngược lại, `test_000158` vốn trùng tham chiếu nhưng bị thay sai một âm và `test_000157` có một âm thừa. Đây là kiểm tra ví dụ, chưa thay cho đánh giá thủ công toàn bộ. V1 và V3–V6 dùng chung tập test đã được xem khi phân tích V1. Cần một tập dữ liệu độc lập để kiểm tra khả năng tổng quát.

## Tái lập và kiểm tra trên Kaggle

Chạy toàn bộ [notebook](E3_Baseline_1.ipynb) theo [hướng dẫn Kaggle](README.md#chạy-trên-kaggle). Các bước 5–7 trong notebook cho phép kiểm tra kết quả theo thứ tự sau.

1. **Chọn trên dev.** Bước 5 đánh giá [24 cấu hình V1](../../../metrics/e3_knowledge_v2/baseline_1_v1/selection.json), [9 cấu hình V2](../../../metrics/e3_knowledge_v2/baseline_1_research/context_dev.json) và [34 cấu hình V3–V6](../../../metrics/e3_knowledge_v2/baseline_1_research/dev_selection.json). Trường `chosen` có giá trị `v6`.
2. **Chấm test.** Bước 6 kiểm tra lựa chọn đã lưu, chấm E1, V1 và bốn phương án V3–V6. Trong cùng thư mục Output, mã `dev_lock` của `run.json` phải khớp `lock_sha256` trong `metrics/e3_knowledge_v2/baseline_1_research/test_comparison.json`. Mã nguồn để đối chiếu nằm trong `code/` của phiên đó.
3. **Đọc kết quả.** Bước 7 hiển thị bảng so sánh và biểu đồ chênh lệch BLEU. Mở `comparison.csv` trong [Output](https://www.kaggle.com/code/nggiaan/sn08-e3-baseline-1-gia-an/output?scriptVersionId=384841953) và đối chiếu với các tệp `metrics/*/*/test.json`. Giữ riêng các tệp trong `predictions/` vì chúng chứa câu nguồn và tham chiếu.
