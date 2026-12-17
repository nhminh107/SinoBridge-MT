# E3 Baseline_2 · Xếp hạng lại bản dịch bằng Knowledge_v2

**Hải · ngochai06** · [Phân công E3](https://github.com/nhminh107/SinoBridge-MT/issues/9) · Đề xuất ngày 17/12/2026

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

## Đánh giá và giới hạn

Đối chiếu trên cùng 510 câu test v1 bằng [bộ chấm chung](../../evaluation/evaluate.py), SacreBLEU với Moses tiếng Việt và chrF++. Tham chiếu test chỉ dùng sau khi đã chọn xong bản dịch. Đo mức chênh với chính top-1 cùng lần sinh để tách tác động của xếp hạng lại. Đối chiếu thêm với [kết quả E1 đã công bố](../../../metrics/e1_fairseq/baseline3/test.json).

| Cấu hình | SacreBLEU | chrF++ |
| --- | ---: | ---: |
| E1 Baseline 3 đã công bố | 36,1926 | 54,2585 |
| E1 top-1 cùng lần sinh | Chưa chấm | Chưa chấm |
| E3 Baseline_2 | Chưa chấm | Chưa chấm |

Chỉ số bổ sung gồm số câu có gợi ý và số câu thay đổi so với top-1. Nếu cả năm ứng viên đều thiếu cách dịch đúng, bước xếp hạng không thể bổ sung bản dịch mới. Nhiều cách đọc trong từ điển có thể không phù hợp văn cảnh Hán cổ.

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
