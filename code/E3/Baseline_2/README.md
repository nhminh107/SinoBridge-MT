# E3 Baseline_2 · Xếp hạng lại bản dịch bằng Knowledge_v2

**Hải · ngochai06** · [Phân công E3](https://github.com/nhminh107/SinoBridge-MT/issues/9) · Đã hoàn tất thực nghiệm trên SN08 v1

## Câu hỏi thực nghiệm

Khi Fairseq đã sinh ra nhiều cách dịch, liệu thông tin về âm đọc và nghĩa của chữ Hán có giúp chọn bản dịch tốt hơn lựa chọn đầu tiên của mô hình? Thí nghiệm dùng lại checkpoint **E1 Baseline 3**. Số 2 trong tên thư mục là mã phương pháp E3 của Hải.

Một chữ có thể có nhiều âm đọc và nghĩa. Chẳng hạn, việc một chữ xuất hiện trong tên người và khi đứng riêng có thể dẫn tới hai cách dịch khác nhau. Vì vậy, phương pháp ưu tiên cụm hai chữ có cách đọc đi liền nhau trong dữ liệu train. Với từng chữ còn lại, phương pháp chỉ dùng gợi ý có bằng chứng từ các cặp train. Nếu không có gợi ý đủ mạnh, giữ lựa chọn ban đầu của Fairseq. Cách này không cần huấn luyện lại mô hình và chỉ chọn trong các câu Fairseq đã sinh.

## Luồng xử lý

```text
Knowledge_v2 + train v1 ──► lọc gợi ý âm đọc và nghĩa theo tần suất
                                       │
Câu nguồn ──► tra cụm hai chữ và chữ đơn ──► điểm khớp từng ứng viên
    │                                                │
    └──► Fairseq E1, beam 5 ──► 5 ứng viên + điểm ───┴──► chọn 1 câu
```

1. Đọc [knowledge.json](https://drive.google.com/file/d/1PgfWiC2E2H8ex7n0FGZYSinqXEojX9Mw/view) trong thư mục Hán–Việt của đề. Dùng `pronunciation_lookup.pronunciations` cho âm đọc và `lexical_retrieval.entries` cho các cụm `target_term` ngắn có `confidence ≥ 0,8`. Giữ nguyên tài nguyên gốc. Không dùng `primary_target` làm nhãn đúng.
2. Trên **train** v1, đếm số cặp chứa chuỗi nguồn và gợi ý đích tương ứng. Với cụm hai chữ Hán liên tiếp, xét hai âm đọc liền nhau theo đúng thứ tự. Chỉ dùng gợi ý xuất hiện cùng nguồn trong ít nhất hai cặp và chiếm ít nhất 35% các cặp có chuỗi nguồn đó. Ưu tiên gợi ý phổ biến nhất, bỏ trường hợp đồng hạng. Tần suất đồng xuất hiện là tín hiệu gần đúng, có thể bị nhiễu bởi từ thông dụng.
3. Vì SN08 tách chữ Hán bằng khoảng trắng, ghép các chữ khi tạo khóa tra cứu. Giữ nguyên đầu vào của Fairseq. Từ trái sang phải, chọn cụm hai chữ trước rồi mới xét chữ đơn. Nếu một gợi ý đích lặp lại, chỉ giữ trọng số lớn nhất. Chấm theo cụm từ nguyên vẹn sau khi chuẩn hóa NFC, chữ thường và khoảng trắng trên bản dùng để so khớp. Giữ nguyên bản dịch đầu ra.
4. Dùng [checkpoint, từ điển và SentencePiece của E1](https://drive.google.com/drive/folders/1tv4tzNseeDAyUAYwmmoE508fkzuxfbBD) để sinh một danh sách ứng viên cho mỗi câu, beam 5. Ghi lại điểm Fairseq đã chuẩn hóa độ dài. Dùng chung danh sách này cho hai phép đo.
5. Tính tỉ lệ trọng số của gợi ý xuất hiện trong ứng viên, với trọng số bằng độ dài cụm nguồn nhân tần suất tương đối. Nếu không có gợi ý, điểm kiến thức bằng 0.

```text
K(y | x) = tổng trọng số các gợi ý khớp y / tổng trọng số gợi ý của x
S(y | x) = điểm Fairseq(y | x) + λ × K(y | x)
```

Chọn ứng viên có S lớn nhất. Khi bằng điểm, giữ thứ tự Fairseq. Thử λ trên **dev** gồm cả 0 để có đối chứng. Chọn SacreBLEU cao nhất, sau đó chrF++ cao nhất, sau cùng ưu tiên λ nhỏ hơn. Khóa cấu hình trước khi chấm test. Nếu λ bằng 0 thắng, báo cáo trung thực và ghi riêng kết quả của cấu hình có sử dụng kiến thức tốt nhất trên dev.

## Kết quả trên SN08 v1

Trên 510 câu test, **E3 tăng 0,1792 điểm SacreBLEU và 0,1553 điểm chrF++** so với lựa chọn đầu tiên của Fairseq. Cả 510 bản dịch khi chạy lại E1 đều trùng với [đầu ra E1 gốc](../../fairseq/output/baseline3.vi). Các lần chấm dùng cùng câu tham chiếu và [bộ đánh giá chung](../../evaluation/evaluate.py). Không có bản dịch rỗng.

| Hệ thống | λ | SacreBLEU | chrF++ |
| --- | ---: | ---: | ---: |
| [E1 Baseline 3 đã công bố](../../../metrics/e1_fairseq/baseline3/test.json) | — | 36,1926 | 54,2585 |
| [E1 top-1 cùng lần sinh](../../../metrics/e1_fairseq/baseline3_replay/test.json) | 0 | 36,1926 | 54,2585 |
| [E3 Baseline_2](../../../metrics/e3_knowledge_v2/baseline_2_v1/test.json) | 0,8 | **36,3718** | **54,4138** |

Từ 17.622 cặp train, bộ lọc giữ lại 10.405 gợi ý, gồm 2.457 gợi ý chữ đơn và 7.948 gợi ý hai chữ. Trong [kết quả test](../../../metrics/e3_knowledge_v2/baseline_2_v1/summary.json), 509/510 câu có gợi ý (99,80%). Xếp hạng lại làm thay đổi 106 bản dịch (20,78%). Số câu thay đổi chỉ cho biết hệ thống đã chọn một bản dịch khác. Để xác định bao nhiêu câu dịch tốt hơn cần đánh giá từng câu.

### Cách chọn λ

Thử bảy giá trị trên 510 câu dev. [Nhật ký lựa chọn](../../../metrics/e3_knowledge_v2/baseline_2_v1/selection.json) ghi nhận **λ = 0,8** dẫn đầu trên cả hai chỉ số. Đây là giá trị cao nhất đã thử. Cấu hình được cố định trước khi chấm test.

| λ trên dev | SacreBLEU | chrF++ | Số câu đổi so với top-1 |
| ---: | ---: | ---: | ---: |
| [0](../../../metrics/e3_knowledge_v2/baseline_2_v1_dev_0/dev.json) | 36,3113 | 55,2215 | 0 |
| [0,025](../../../metrics/e3_knowledge_v2/baseline_2_v1_dev_1/dev.json) | 36,3847 | 55,2722 | 5 |
| [0,05](../../../metrics/e3_knowledge_v2/baseline_2_v1_dev_2/dev.json) | 36,4320 | 55,3073 | 14 |
| [0,1](../../../metrics/e3_knowledge_v2/baseline_2_v1_dev_3/dev.json) | 36,5548 | 55,4072 | 26 |
| [0,2](../../../metrics/e3_knowledge_v2/baseline_2_v1_dev_4/dev.json) | 36,7099 | 55,5699 | 50 |
| [0,4](../../../metrics/e3_knowledge_v2/baseline_2_v1_dev_5/dev.json) | 36,7780 | 55,6549 | 82 |
| [0,8](../../../metrics/e3_knowledge_v2/baseline_2_v1_dev_6/dev.json) | **36,8220** | **55,7002** | 116 |

### Độ tin cậy và giới hạn

Để ước lượng độ bất định của chênh lệch E3 trừ E1, lấy mẫu có hoàn lại 510 ID test, dùng cùng các ID cho hai hệ thống và tính lại điểm toàn tập. Lặp 5.000 lần với `numpy.random.default_rng(42)`. [Khoảng tin cậy bootstrap 95%](../../../metrics/e3_knowledge_v2/baseline_2_v1/bootstrap.json) theo phân vị 2,5% và 97,5% là **[−0,1235, +0,4703]** cho SacreBLEU và **[−0,0589, +0,3616]** cho chrF++. Cả hai khoảng đều chứa 0. Mức tăng quan sát được trên test v1 còn nhỏ và chưa đủ bằng chứng để kết luận phương pháp cải thiện ổn định.

Bước xếp hạng chỉ có thể chọn trong năm ứng viên. Nếu cả năm đều thiếu cách dịch phù hợp, kiến thức không thể bổ sung cách dịch mới. Nhiều âm đọc trong từ điển cũng có thể không phù hợp với văn cảnh Hán cổ.

### Cấu hình và bằng chứng

- [Cấu hình thực nghiệm](../../../configs/e3_knowledge_v2/Baseline_2.yaml) ghi checkpoint E1, revision dữ liệu, checksum và môi trường Kaggle Tesla T4. [Cấu hình đầu vào](config.json) giữ nguyên danh sách λ để tái lập bước chọn trên dev.
- [Bảng đối chiếu](../../../metrics/e3_knowledge_v2/baseline_2_v1/comparison.csv) được kiểm tra bằng cách chấm lại chín tệp dự đoán của Kaggle. SacreBLEU 2.6.0 dùng Moses tiếng Việt từ sacremoses 0.1.1. chrF++ tính trên văn bản trước bước Moses. Mỗi tệp metrics có cấu hình và signature tương ứng.
- Các đường dẫn `predictions/` trong metrics tính từ thư mục `E3_Baseline_2/` trong Output riêng tư. Output chỉ có bản dịch được chọn và checksum của danh sách ứng viên. Để lấy lại cả năm ứng viên, chạy bước sinh với checkpoint và cấu hình đã ghi.

## Chạy trên Kaggle

Từ thư mục gốc của repo, dùng Python 3.10 trở lên để chạy hai lệnh dưới. Cả hai chỉ cần thư viện chuẩn.

```bash
python -m unittest discover -s code/E3/Baseline_2
python code/E3/Baseline_2/bundle.py
```

1. Import `artifacts/processed/e3_knowledge_v2/hai/E3_Baseline_2.ipynb` vào một Kaggle Notebook riêng tư. Tệp này đóng gói mã nguồn, cấu hình và metrics E1. Notebook không chứa khóa truy cập, dữ liệu hay trọng số.
2. Bật Internet, chọn GPU T4 và cấp quyền dùng secret `HF_TOKEN` có quyền đọc [SN08 v1](https://huggingface.co/datasets/SinoBridge/sn08-data). Nếu Drive giới hạn tải, gắn một Input riêng tư gồm `knowledge.json`, `checkpoint_best.pt`, `spm.model` và `dict.shared.txt` từ đúng các liên kết trên.
3. Chạy lần lượt các cell. Notebook thiết lập môi trường Python 3.10 riêng, kiểm thử, lấy dữ liệu, sinh năm ứng viên cho mỗi câu rồi tải bản tham chiếu cho bước chấm. Đợi hết phiên trước khi lấy kết quả trong `/kaggle/working/E3_Baseline_2/`. Không công khai Output.

## Chạy từ mã nguồn

[config.json](config.json) cố định revision, seed 42, beam 5, batch 16, giới hạn 200 token và hệ số phạt độ dài 1. Các giá trị λ gồm 0, 0,025, 0,05, 0,1, 0,2, 0,4 và 0,8. Mỗi lần chạy dùng cùng bộ trọng số và cùng danh sách ứng viên cho đối chứng lẫn E3. Batch có thể khác notebook E1 vốn dùng giới hạn 2.048 token.

Chuẩn bị Python 3.10 trên Linux có PyTorch CUDA 2.11.0, sau đó chạy từ thư mục gốc repo. Đặt bốn tệp Drive trong `artifacts/processed/e3_knowledge_v2/hai/inputs/` và bản v1 tại `data/sn08-data/<dataset_revision>/processed/v1/` gồm manifest, train.jsonl, dev và test với các đuôi .ids, .cn, .vi.

```bash
python -m pip install pip==24.0
python -m pip install -r code/E3/Baseline_2/requirements.txt
python -m pip install --no-deps fairseq==0.12.2
python code/E3/Baseline_2/generate.py
python code/E3/Baseline_2/evaluate_e3.py
```

[generate.py](generate.py) ghi ứng viên riêng tư vào `artifacts/processed/e3_knowledge_v2/hai/candidates/`. Dùng `--cpu` khi cần hoặc `--output` để chọn thư mục ứng viên mới. [evaluate_e3.py](evaluate_e3.py) nhận đường dẫn đó qua `--candidates`. Dùng `--fit-only` nếu chỉ muốn tạo gợi ý từ train. Khi chấm lại, dùng `--output` để chọn thư mục kết quả mới. Đường dẫn mặc định là `artifacts/processed/e3_knowledge_v2/hai/baseline_2_v1/`.

| Tệp trong thư mục kết quả | Nội dung |
| --- | --- |
| `cues.json`, `fit.json` | Bảng gợi ý và thống kê train, checksum tài nguyên |
| `selection.json` | Cấu hình, checksum, điểm từng λ trên dev và lựa chọn trước khi chấm test |
| `predictions/e3_knowledge_v2/baseline_2_v1/test.jsonl` | Bản dịch 510 câu đã ghép tham chiếu sau khi chọn |
| `metrics/e3_knowledge_v2/baseline_2_v1/test.json` | Điểm, chữ ký bộ chấm, số câu thay đổi |
| `metrics/comparison.csv`, `summary.json` | Đối chiếu E1 đã công bố, E1 chạy lại, E3 và độ phủ gợi ý |

## Bàn giao

Dùng Python 3.10, Fairseq 0.12.2, PyTorch, SentencePiece, SacreBLEU 2.6.0 và sacremoses 0.1.1. Chuẩn bị [dữ liệu v1](../../../DATASET.md) và các tệp từ Drive nêu trên. Không dùng tập test để chọn gợi ý hoặc điều chỉnh λ. Lưu cấu hình, mã kiểm tra tệp đầu vào, kết quả dev, predictions theo [quy ước chung](../../../predictions/README.md) và metrics theo từng lần chạy. Đầu ra chứa câu gốc và tham chiếu chỉ chia sẻ riêng trong nhóm.

Checkpoint sử dụng lại nguyên trạng từ E1. Khi bàn giao trên [Drive của nhóm](https://drive.google.com/drive/folders/1AyBgShTr7M-ZB1FoWvhAZiNnzb2jNYz2), đính kèm cấu hình xếp hạng, bảng gợi ý học từ train và đường dẫn checkpoint để khôi phục đúng phương pháp.
