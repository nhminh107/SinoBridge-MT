# E3 Baseline_1 · Sửa bản dịch Hán cổ bằng Knowledge_v2

Gia An · [Issue #9](https://github.com/nhminh107/SinoBridge-MT/issues/9) · 19/12/2026

`experiment_id = e3_knowledge_v2` · `run_id = Baseline_1` · [Cấu hình](../../../configs/e3_knowledge_v2/Baseline_1.yaml) · [Điểm chính](../../../metrics/e3_knowledge_v2/Baseline_1/test.json) · [So sánh ba phương pháp](COMPARISON.md)

[V8](V8.md) giảm số câu thay đổi so với E1 từ 259 xuống 150, đạt 36,3817 BLEU và 54,4842 chrF++ khi chấm lại. [Notebook V8](E3_Baseline_1_V8.ipynb) được lưu riêng.

**Nghiên cứu tiếp theo.** [V7](V7.md) đạt 36,2763 BLEU và 54,4032 chrF++ trên test. [Notebook V7](E3_Baseline_1_V7.ipynb) và kết quả mang mã `baseline_1_v7` được lưu riêng để có thể đối chiếu với bản bàn giao V6.

## Kết quả V1–V6 trên Kaggle

[Notebook Version 1](https://www.kaggle.com/code/nggiaan/sn08-e3-baseline-1-gia-an?scriptVersionId=384841953) hoàn thành trong 281,8 giây trên Tesla T4. Cả 10 kiểm thử đều đạt. **V6** có SacreBLEU cao nhất trên dev và được chọn để báo cáo. Số phiên bản notebook trên Kaggle và tên các phương án V1–V6 là hai cách đánh số riêng.

| Phương án | BLEU dev | BLEU test | chrF++ test | Số câu đã chấm | Số câu khác E1 |
|---|---:|---:|---:|---:|---:|
| E1 Baseline 3 | 36,3113 | 36,1926 | 54,2585 | 510/510 | — |
| **E3 Baseline_1 · V6** | **36,5474** | **36,2270** | **54,2720** | **510/510** | **55** |

V6 sửa 55 câu và giữ nguyên 455 câu. Cả 510 câu đều được chấm. Số câu được sửa không cho biết bao nhiêu câu dịch đúng hơn.

V6 kết hợp gợi ý sửa từng âm, tên riêng và cụm từ. Fairseq chấm các phương án để quyết định giữ hay sửa bản dịch. Mức tăng trên test là **0,0344 điểm BLEU** và **0,0134 điểm chrF++**. Khoảng bootstrap 95% của chênh lệch BLEU chứa 0, nên chưa đủ bằng chứng rằng mức tăng sẽ duy trì trên dữ liệu mới. Xem [phân tích V1–V6](RESEARCH.md).

## Chạy trên Kaggle

1. Tạo notebook **Private** và chọn **File → Import Notebook** để nhập [E3_Baseline_1.ipynb](E3_Baseline_1.ipynb). Bật Internet và chọn GPU T4 ×2. Mã suy luận sử dụng một GPU.
2. Trong **Add-ons → Secrets**, gắn `HF_TOKEN` có quyền đọc [SN08 v1](https://huggingface.co/datasets/SinoBridge/sn08-data/tree/24cba0747463a7a47f7ce3e1a0a6314a5a8e1e8f/processed/v1). Mỗi thành viên dùng token riêng.
3. Chọn **Save Version → Save & Run All**. Notebook tạo môi trường Python 3.10, cài PyTorch 2.5.1 và Fairseq 0.12.2, chạy kiểm thử rồi tải dữ liệu. Nếu Drive giới hạn lượt tải, gắn các tệp gốc qua Kaggle Input riêng tư. Notebook kiểm tra SHA-256 theo [config.json](config.json).
4. Mở **Output** và chọn thư mục `sn08-an-…`. Xem `comparison.csv` để so sánh điểm và `run.json` để kiểm tra GPU, phiên bản dữ liệu và mã SHA-256 của lựa chọn trên dev.

Notebook có sẵn mã nguồn và [bộ chấm chung](../../evaluation/evaluate.py). [bundle.py](bundle.py) đóng gói mã và cấu hình vào notebook, bao gồm phần chuyển mô hình và tensor sang GPU. Không huấn luyện thêm hay thay đổi trọng số E1.

## Bàn giao Baseline_1

Bản dịch được chọn trên dev mang mã `baseline_1_v6` trong Kaggle Version 1. Bản bàn giao đổi trường `run_id` thành `Baseline_1`, giữ nguyên 510 câu và tính lại SHA-256 cho JSONL. Khi tổng hợp kết quả nhóm, dùng một dòng **Baseline_1** cho Gia An. Các thư mục `baseline_1_v*` lưu các biến thể nghiên cứu.

- [Baseline_1.yaml](../../../configs/e3_knowledge_v2/Baseline_1.yaml) ghi cấu hình thực nghiệm, dữ liệu, trọng số, ngưỡng đã chọn và đường dẫn đầu ra. [config.json](config.json) giữ các tham số và SHA-256 mà mã sinh bản dịch đọc trực tiếp.
- [test.json](../../../metrics/e3_knowledge_v2/Baseline_1/test.json) chứa điểm chính. [comparison.csv](../../../metrics/e3_knowledge_v2/Baseline_1/comparison.csv) so sánh ba thành viên với E1. Tệp cùng tên ở gốc Output Kaggle so sánh riêng các biến thể của Gia An.
- Bước 8 trong [notebook bàn giao](E3_Baseline_1.ipynb) tạo `Baseline_1_review_private.zip` gồm `predictions/e3_knowledge_v2/Baseline_1/test.jsonl` và `review.csv`. Chỉ chia sẻ ZIP với thành viên có quyền đọc dữ liệu. Giữ riêng với gói checkpoint.
- `review.csv` lấy 100 câu test đầu tiên theo thứ tự gốc, kể cả các câu được giữ nguyên. Điền 1 nếu có lỗi, 0 nếu không có lỗi cho từng cột `ENTITY_ERROR` và `NUMBER_OR_TIME_ERROR`. Ô trống nghĩa là chưa chấm.

Kaggle Version 1 đã hoàn tất các bước 1–7. Để xuất cùng bộ bàn giao từ Output đã có, dùng [export_handoff.py](export_handoff.py) với thư mục nguồn chứa `run.json` và một thư mục riêng tư. Ví dụ trong Kaggle, khi biến `out` đã được tạo ở bước 7, chạy `run(py, code/'export_handoff.py', out, out)` với mã trong notebook bàn giao. Khi xuất lại vào cùng thư mục, chương trình giữ nguyên nhãn hợp lệ và dừng nếu các câu đã thay đổi.

## Tệp kết quả của Kaggle Version 1

| Tệp trong [Output riêng tư](https://www.kaggle.com/code/nggiaan/sn08-e3-baseline-1-gia-an/output?scriptVersionId=384841953) | Nội dung |
|---|---|
| `comparison.csv` | E1 và năm phương án E3 trên test, mỗi phương án đủ 510 dự đoán theo thứ tự ID và không có câu trống. V2 chỉ thử trên dev. |
| `metrics/e3_knowledge_v2/baseline_1_research/` | [Chọn V6 trên dev](../../../metrics/e3_knowledge_v2/baseline_1_research/dev_selection.json), [so sánh trên test](../../../metrics/e3_knowledge_v2/baseline_1_research/test_comparison.json) và [bootstrap](../../../metrics/e3_knowledge_v2/baseline_1_research/stability.json). |
| `metrics/e3_knowledge_v2/baseline_1_v6/test.json` | [Điểm của biến thể V6](../../../metrics/e3_knowledge_v2/baseline_1_v6/test.json) và mã kiểm tra tệp dự đoán. |
| `predictions/e3_knowledge_v2/baseline_1_v6/` | Bản dịch `test.jsonl` và danh sách sửa `test.edits.json`. |
| `lexicon.json` | Từ điển học từ Knowledge và 17.622 cặp train. |

Giữ Output riêng tư vì tệp dự đoán chứa câu nguồn và tham chiếu. Khi xác minh SHA-256, dùng mã nguồn, cấu hình và kết quả trong cùng một phiên bản Output.

## V1 · Câu hỏi và kết quả

Khi Fairseq đã dịch đúng một âm của cụm hai chữ nhưng thiếu âm còn lại, liệu có thể dùng Knowledge_v2 để sửa đúng vị trí đó? Phương pháp chỉ đọc bản dịch đứng đầu. Nó có thể đưa vào một âm chưa có trong bản dịch mà không cần chạy lại Beam Search hay thay đổi trọng số Transformer.

| Tập | Phương pháp | SacreBLEU | chrF++ | Câu thay đổi |
|---|---|---:|---:|---:|
| Dev | E1 Baseline 3 | 36,3113 | 55,2215 | — |
| Dev | E3 Baseline_1 · V1 | 36,3582 | 55,2615 | 12/510 |
| Test | E1 Baseline 3 | 36,1926 | 54,2585 | — |
| Test | E3 Baseline_1 · V1 | 36,2127 | 54,2607 | 5/510 |
| Test | Chênh lệch V1 − E1 | +0,0201 | +0,0022 | |

Chênh lệch rất nhỏ. Kiểm tra đầu ra cho thấy có chỗ khôi phục đúng một cụm từ nhưng cũng có chỗ đổi một từ thuần Việt đúng thành âm Hán–Việt không phù hợp. V1 giữ nguyên 505/510 câu. Năm câu được sửa chưa đủ để kết luận về cải thiện ngữ nghĩa hay độ chính xác tên riêng.

### Quy trình của V1

```text
Knowledge_v2 + 17.622 cặp train v1 → âm theo chữ + các cặp âm có bằng chứng
                                                      ↓
Câu Hán → SentencePiece → Fairseq E1 → bản dịch đầu tiên → sửa có điều kiện → chấm
```

1. [generate.py](generate.py) nạp nguyên [checkpoint E1 Baseline 3, từ điển và tokenizer](https://drive.google.com/drive/folders/1tv4tzNseeDAyUAYwmmoE508fkzuxfbBD). Notebook dùng Tesla T4 với FP32, seed 42, batch 24, beam 5, độ dài tối đa 200 theo cấu hình mặc định của SequenceGenerator, length penalty 1. Chỉ đọc ID và câu nguồn khi sinh. Kết quả test trùng 510/510 dòng với bản dịch E1 của nhóm trong `code/fairseq/output/baseline3.vi`.
2. [postedit.py](postedit.py) lấy danh sách âm từ `pronunciation_lookup.pronunciations` trong [knowledge.json của đề](https://drive.google.com/file/d/1PgfWiC2E2H8ex7n0FGZYSinqXEojX9Mw/view). Giữ nguyên file gốc. Với mỗi chữ, đếm số câu train chứa chữ và có âm tương ứng trong bản dịch. Chọn âm có số đếm cao nhất, bỏ đồng hạng. Độ tin cậy bằng số đếm đó chia cho số câu chứa chữ. Thu được 3.448 ánh xạ trước khi áp ngưỡng. Đồng xuất hiện trong câu chỉ là ước lượng liên kết.
3. Xét các cặp chữ liền nhau. Giữ cặp nếu hai âm tương ứng xuất hiện liền nhau, đúng thứ tự trong ít nhất 2 bản dịch và ít nhất 65% số câu train chứa cặp chữ. Có 6.593 cặp đạt điều kiện này.
4. Nếu âm dự kiến vắng mặt, dùng âm lân cận đã xuất hiện để suy ra vị trí cần thay. Xét tối đa hai vị trí liên tục mỗi phía. Âm dự kiến và âm làm mốc phải có ít nhất 2 lần đồng xuất hiện với chữ tương ứng và đạt ngưỡng độ tin cậy. Bỏ qua khi các mốc chỉ tới vị trí khác nhau hoặc nhiều đề xuất xung đột. Tính mọi đề xuất trên bản dịch ban đầu. Không chèn hay xóa từ.
5. [run.py](run.py) thử 24 cấu hình trên dev. Chế độ `plain` dùng các mốc duy nhất trong bản dịch. Chế độ `pair` còn yêu cầu mốc liền kề thuộc cặp đạt điều kiện ở bước 3. Cả hai bảo vệ âm đã có căn cứ từ câu nguồn. Chế độ `repeat` chỉ sửa vị trí lặp liên tiếp và cho phép mốc lặp đôi. Thử ngưỡng 0,30 / 0,50 / 0,75 / 0,90 và tối thiểu 1 hoặc 2 mốc. Ưu tiên SacreBLEU, rồi chrF++, rồi ít thay đổi hơn. E1 là đối chứng độc lập.
6. Quy tắc rộng nhất (`plain`, 0,30, 1 mốc) sửa 380 vị trí trên dev và làm BLEU giảm còn 33,8532. Khóa cấu hình tốt nhất trên dev là **pair, 0,30, 1 mốc** trước khi chấm test. Chỉ ghép tham chiếu sau khi hoàn tất bản dịch. Dùng [bộ chấm chung](../../evaluation/evaluate.py) với Moses tiếng Việt và chrF++.

Xem [điểm E1](../../../metrics/e1_fairseq/baseline3_replay_an/test.json), [điểm V1](../../../metrics/e3_knowledge_v2/baseline_1_v1/test.json) và [24 cấu hình V1 trên dev](../../../metrics/e3_knowledge_v2/baseline_1_v1/selection.json).
