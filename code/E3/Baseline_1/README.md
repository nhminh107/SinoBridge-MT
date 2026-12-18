# E3 Baseline_1 · Sửa âm Hán–Việt sau khi Fairseq dịch

Gia An · [Issue #9](https://github.com/nhminh107/SinoBridge-MT/issues/9) · 18/12/2026
`experiment_id = e3_knowledge_v2` · `run_id = baseline_1_v1` · SN08 Hán cổ → tiếng Việt

## Kết quả cập nhật · V1–V6

**V6** là phương án chọn trên dev. Trên test, V6 đạt **36,2270 SacreBLEU** và **54,2720 chrF++**, tăng lần lượt 0,0344 và 0,0134 điểm so với E1. V5 đạt BLEU cao hơn trên test. Mức tăng của cả hai còn nhỏ và chưa ổn định qua lấy mẫu lại.

Xem [phương pháp, kết quả và lệnh tái lập V2–V6](RESEARCH.md). Các phần dưới đây ghi lại phiên bản V1 để làm đối chứng.

## V1 · Câu hỏi và kết quả

Khi Fairseq đã dịch đúng một âm của cụm hai chữ nhưng thiếu âm còn lại, liệu có thể dùng Knowledge_v2 để sửa đúng vị trí đó? Phương pháp chỉ đọc bản dịch đứng đầu. Nó có thể đưa vào một âm chưa có trong bản dịch mà không cần chạy lại Beam Search hay thay đổi trọng số Transformer.

| Tập | Phương pháp | SacreBLEU | chrF++ | Câu thay đổi |
|---|---|---:|---:|---:|
| Dev | E1 Baseline 3 | 36,3113 | 55,2215 | — |
| Dev | E3 Baseline_1 | 36,3582 | 55,2615 | 12/510 |
| Test | E1 Baseline 3 chạy lại | 36,1926 | 54,2585 | — |
| Test | E3 Baseline_1 | 36,2127 | 54,2607 | 5/510 |
| Test | Chênh lệch E3 − E1 | +0,0201 | +0,0022 | |

Chênh lệch rất nhỏ. Kiểm tra đầu ra cho thấy có chỗ khôi phục đúng một cụm từ nhưng cũng có chỗ đổi một từ thuần Việt đúng thành âm Hán–Việt không phù hợp. Với 505 câu được giữ nguyên và chỉ một lần chạy, chưa đủ bằng chứng về cải thiện ngữ nghĩa hay độ chính xác tên riêng.

## Quy trình

```text
Knowledge_v2 + 17.622 cặp train v1 → âm theo chữ + các cặp âm có bằng chứng
                                                      ↓
Câu Hán → SentencePiece → Fairseq E1 → bản dịch đầu tiên → sửa có điều kiện → chấm
```

1. [generate.py](generate.py) nạp nguyên [checkpoint E1 Baseline 3, từ điển và tokenizer](https://drive.google.com/drive/folders/1tv4tzNseeDAyUAYwmmoE508fkzuxfbBD). CPU FP32, seed 42, batch 24, beam 5, độ dài tối đa 200 theo cấu hình mặc định của SequenceGenerator, length penalty 1. Chỉ đọc ID và câu nguồn khi sinh. Kết quả test trùng 510/510 dòng với [E1](../../fairseq/output/baseline3.vi).
2. [postedit.py](postedit.py) lấy danh sách âm từ `pronunciation_lookup.pronunciations` trong [knowledge.json của đề](https://drive.google.com/file/d/1PgfWiC2E2H8ex7n0FGZYSinqXEojX9Mw/view). Giữ nguyên file gốc. Với mỗi chữ, đếm số câu train chứa chữ và có âm tương ứng trong bản dịch. Chọn âm có số đếm cao nhất, bỏ đồng hạng. Độ tin cậy bằng số đếm đó chia cho số câu chứa chữ. Thu được 3.448 ánh xạ trước khi áp ngưỡng. Đồng xuất hiện trong câu chỉ là ước lượng liên kết.
3. Xét các cặp chữ liền nhau. Giữ cặp nếu hai âm tương ứng xuất hiện liền nhau, đúng thứ tự trong ít nhất 2 bản dịch và ít nhất 65% số câu train chứa cặp chữ. Có 6.593 cặp đạt điều kiện này.
4. Nếu âm dự kiến vắng mặt, dùng âm lân cận đã xuất hiện để suy ra vị trí cần thay. Xét tối đa hai vị trí liên tục mỗi phía. Âm dự kiến và âm làm mốc phải có ít nhất 2 lần đồng xuất hiện với chữ tương ứng và đạt ngưỡng độ tin cậy. Bỏ qua khi các mốc chỉ tới vị trí khác nhau hoặc nhiều đề xuất xung đột. Tính mọi đề xuất trên bản dịch ban đầu. Không chèn hay xóa từ.
5. [run.py](run.py) thử 24 cấu hình trên dev. Chế độ `plain` dùng các mốc duy nhất trong bản dịch. Chế độ `pair` còn yêu cầu mốc liền kề thuộc cặp đạt điều kiện ở bước 3. Cả hai bảo vệ âm đã có căn cứ từ câu nguồn. Chế độ `repeat` chỉ sửa vị trí lặp liên tiếp và cho phép mốc lặp đôi. Thử ngưỡng 0,30 / 0,50 / 0,75 / 0,90 và tối thiểu 1 hoặc 2 mốc. Ưu tiên SacreBLEU, rồi chrF++, rồi ít thay đổi hơn. E1 là đối chứng độc lập.
6. Quy tắc rộng nhất (`plain`, 0,30, 1 mốc) sửa 380 vị trí trên dev và làm BLEU giảm còn 33,8532. Khóa cấu hình tốt nhất trên dev là **pair, 0,30, 1 mốc** trước khi chấm test. Chỉ ghép tham chiếu sau khi hoàn tất bản dịch. Dùng [bộ chấm chung](../../evaluation/evaluate.py) với Moses tiếng Việt và chrF++.

## Tái lập từ thư mục gốc repo

Cần Python 3.10 và các file riêng tư của nhóm. Tạo dữ liệu theo [DATASET.md](../../../DATASET.md) hoặc đặt bản [v1](https://huggingface.co/datasets/SinoBridge/sn08-data/tree/24cba0747463a7a47f7ce3e1a0a6314a5a8e1e8f/processed/v1) vào `artifacts/processed/shared/v1/`. Đặt ba file E1 vào `artifacts/e3_an/e1/`. Biến môi trường bên dưới trỏ đến thư mục gốc chứa knowledge.json và các thư mục train, dev, test.

```bash
export SN08_DATASET_ROOT="$HOME/Downloads/CH-K35/zh-vi"
B=code/E3/Baseline_1
python3.10 -m venv artifacts/e3_an/venv
source artifacts/e3_an/venv/bin/activate
python -m pip install pip==24.0 setuptools==69.5.1 wheel==0.43.0 packaging==24.0
python -m pip install -r "$B/requirements.txt"
READTHEDOCS=1 python -m pip install --no-build-isolation --no-deps fairseq==0.12.2
python -m unittest discover -s "$B"
python "$B/generate.py"
python "$B/run.py" --dev-only
python "$B/run.py"
```

Phiên chạy dùng macOS arm64. Cờ READTHEDOCS bỏ qua phần mở rộng C++ tùy chọn khi cài Fairseq. Pipeline này chỉ cần suy luận. [config.json](config.json) ghi SHA-256 của đầu vào và hai file dự đoán thô từ lần chạy đã báo cáo. Nếu môi trường khác sinh kết quả khác, dừng và kiểm tra sai lệch trước khi lập run mới.

## Bàn giao

- [Kết quả E1 chạy lại](../../../metrics/e1_fairseq/baseline3_replay_an/test.json), [kết quả E3](../../../metrics/e3_knowledge_v2/baseline_1_v1/test.json), [toàn bộ cấu hình dev và lựa chọn](../../../metrics/e3_knowledge_v2/baseline_1_v1/selection.json).
- Bản dịch và lịch sử thay đổi nằm trong `predictions/e3_knowledge_v2/baseline_1_v1/`. Bản đối chứng ở `predictions/e1_fairseq/baseline3_replay_an/`. Giữ các file này trong phạm vi nhóm.
- Không huấn luyện thêm. Bộ khôi phục gồm ba file E1, `config.json` và `artifacts/e3_an/lexicon.json`. Có thể tái tạo từ điển từ train và Knowledge. Mã hậu xử lý do nhóm tự triển khai theo Issue #9. Chưa thấy mã tích hợp mẫu của giảng viên trong gói dữ liệu đã kiểm tra.
