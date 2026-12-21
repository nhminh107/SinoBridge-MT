# E3 · So sánh ba cách tích hợp Knowledge_v2

Cả ba phương pháp đều tăng điểm so với E1 Baseline 3 trên 510 câu test SN08 v1. **Minh đạt SacreBLEU cao nhất. Bản tái lập của Hải đạt chrF++ cao nhất.** Gia An đạt mức tăng nhỏ ở cả hai thước đo. Chưa có số đo thời gian và bộ nhớ trên cùng môi trường để xếp hạng chi phí tính toán.

| Phương pháp | SacreBLEU | Δ BLEU | chrF++ | Δ chrF++ | Câu khác E1 |
|---|---:|---:|---:|---:|---:|
| E1 Baseline 3 | 36,1926 | — | 54,2585 | — | — |
| Gia An · Baseline_1 (V6) | 36,2270 | +0,0344 | 54,2720 | +0,0134 | 55 |
| Gia An · [V7 nghiên cứu](V7.md) | 36,2763 | +0,0837 | 54,4032 | +0,1447 | 259 |
| Hải · Baseline_2 (tái lập) | 36,3718 | +0,1792 | **54,4138** | **+0,1553** | 106 |
| Minh · Baseline3 | **36,5208** | **+0,3282** | 54,2640 | +0,0055 | Chưa có JSONL |

[Bảng CSV có V7](../../../metrics/e3_knowledge_v2/baseline_1_v7/comparison.csv) và [bảng gốc](../../../metrics/e3_knowledge_v2/Baseline_1/comparison.csv) dùng điểm toàn tập, tính chênh lệch trước khi làm tròn. Cả năm bộ kết quả đều ghi 510 câu, 0 bản dịch trống. Số câu thay đổi đo mức can thiệp vào bản dịch E1, không đo số câu sửa đúng.

[Thử nghiệm V8](V8.md) của Gia An đạt 36,3817 BLEU và 54,4842 chrF++ với 150 câu khác E1. Khi chấm lại, V8 cao hơn bản tái lập Hải 0,0099 BLEU và 0,0704 chrF++, thấp hơn Minh 0,1391 BLEU. Bảng trên giữ các mốc trước V8 để đối chiếu.

## Knowledge tác động ở đâu?

| Thành viên | Cách tạo bản dịch | Khả năng và giới hạn |
|---|---|---|
| Gia An | Sau khi Fairseq dịch xong, V6 đề xuất sửa âm, tên riêng hoặc cụm từ. Mô hình chấm lại ứng viên và có thể giữ nguyên câu gốc. | Có thể bổ sung cách đọc thiếu trong bản dịch đầu tiên. Chỉ chọn tối đa một đề xuất mỗi câu. |
| Gia An · V7 | Chọn lại một trong 5 câu theo độ đồng thuận và bảng từ học từ train. Sau đó sửa theo Knowledge. | Có thể thay cả câu và sửa tối đa 3 vị trí. BLEU tăng nhẹ do giảm phạt câu ngắn, nhưng độ chính xác n-gram giảm. |
| Hải | Fairseq sinh 5 ứng viên. Phương pháp cộng điểm khớp gợi ý âm và nghĩa, với λ = 0,8 do dev chọn. | Có thể thay cả câu bằng một phương án khác. Nếu cả 5 phương án đều thiếu cách dịch đúng thì không thể tạo phương án mới. |
| Minh | Khi sinh từng token, truy vấn 4 láng giềng trong kho 385.904 vector từ train. Knowledge tăng trọng số cho token phù hợp rồi trộn xác suất với Fairseq. | Có thể điều chỉnh ngay trong quá trình giải mã. Cần xây và truy vấn chỉ mục FAISS. |

SacreBLEU ở đây so sánh các chuỗi từ sau khi tách bằng Moses tiếng Việt. chrF++ kết hợp các chuỗi ký tự và từ. Hai thước đo cho thứ hạng khác nhau. Nếu ưu tiên BLEU, chọn Minh theo điểm quan sát. Nếu ưu tiên chrF++, cần đối chiếu thêm với kết quả Hải công bố. Để kết luận về tên riêng, số và thời gian, cần chấm cùng 100 câu cho cả ba phương pháp.

## Nguồn và kiểm tra tính so sánh

- [E1 của nhóm](https://github.com/nhminh107/SinoBridge-MT/blob/7bcd05135a2752cc6120a0acf58d2e1c0ed40007/metrics/e1_fairseq/baseline3/test.json) là mốc chung. Đầu ra E1 của Gia An và đối chứng trong bản tái lập của Hải đều khớp từng câu với `baseline3.vi`.
- [Gia An](../../../metrics/e3_knowledge_v2/Baseline_1/test.json) dùng V6 được chọn trên dev trong [Kaggle Version 1](https://www.kaggle.com/code/nggiaan/sn08-e3-baseline-1-gia-an?scriptVersionId=384841953). Đã chấm lại bản xuất với mã Baseline_1 và xác nhận điểm giữ nguyên.
- [Nhánh Hải tại 463adc8](https://github.com/nhminh107/SinoBridge-MT/tree/463adc818173e5083ddcddef09f04751c872dce4/code/E3/Baseline_2) chưa công bố điểm E3. Số liệu ở đây lấy từ bản tái lập độc lập, đã đối chiếu mã nguồn với commit và chấm lại JSONL bằng bộ chấm chung. Trong 106 câu đổi so với E1 có 20 câu V6 của Gia An cũng thay đổi.
- [Minh tại 7bcd051](https://github.com/nhminh107/SinoBridge-MT/blob/7bcd05135a2752cc6120a0acf58d2e1c0ed40007/metrics/e3_knowledge_v2/Baseline3/test.json) đã công bố điểm và SHA-256 của dự đoán. Chưa có JSONL riêng tư của Minh để chấm lại hay kiểm tra mức thay đổi từng câu.
- Hàm `compare` trong [bộ chấm chung](../../evaluation/evaluate.py) đã xác nhận cùng split, số câu, SHA-256 nguồn và tham chiếu, cùng giao thức Moses, SacreBLEU 2.6.0 và chrF++. Các phương pháp cùng sử dụng E1 Baseline 3 theo tài liệu. [Cấu hình của Minh](https://github.com/nhminh107/SinoBridge-MT/blob/7bcd05135a2752cc6120a0acf58d2e1c0ed40007/configs/e3_knowledge_v2/Baseline3.yaml) chưa ghi SHA-256 của trọng số.

## Độ ổn định của chênh lệch BLEU

Lấy mẫu có hoàn lại theo cặp 5.000 lần, mỗi lần 510 câu cùng chỉ số, seed 42, theo cách tính của [stability.py](stability.py). [V7 so với E1](V7.md) có khoảng 95% [−0,3063, +0,4395]. Với bản bàn giao V6, khoảng phân vị 95% của Gia An so với E1 là [−0,0969, +0,1741], của bản tái lập Hải so với E1 là [−0,1235, +0,4703] và của Hải so với Gia An là [−0,1666, +0,4503]. Các khoảng đều chứa 0. Chưa thể kết luận thứ hạng BLEU ổn định trên dữ liệu mới. Không tính khoảng này cho Minh khi thiếu dự đoán từng câu.
