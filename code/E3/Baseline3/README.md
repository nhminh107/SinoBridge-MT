# Baseline3

Baseline3 dịch *Đại Việt Sử ký toàn thư* từ Hán cổ sang tiếng Việt bằng **Knowledge-Enhanced kNN-MT**. Mô hình giữ nguyên trọng số Fairseq của E1. Ở mỗi bước dịch, mô hình tìm các ngữ cảnh tương tự trong tập train, sau đó dùng cách đọc và nghĩa của chữ Hán để tăng trọng số cho token phù hợp.

## Pipeline

[Notebook Baseline3](Baseline3.ipynb) xây kho vector và bảng tra Knowledge một lần trước khi dịch. Trong quá trình sinh câu, mỗi giả thuyết trong beam search truy vấn hai nguồn này ở từng bước.

```mermaid
flowchart TD
    A["17.622 cặp câu train"] --> B["Fairseq với teacher forcing"]
    B --> C["FAISS và mảng ID token đích"]
    D["knowledge.json"] --> E["Bảng tra chữ Hán → chuỗi token tiếng Việt"]
    F["Câu nguồn và phần dịch đã sinh"] --> G["Fairseq Encoder–Decoder"]
    G -->|Vector Decoder| H["Tìm 4 láng giềng gần nhất"]
    C --> H
    G -->|Cross-attention| I["Chọn token nguồn và tra từng chữ Hán"]
    E --> I
    H --> J["Tăng trọng số, cộng theo token và chuẩn hóa"]
    I --> J
    J -->|20%| K["Phân phối xác suất cuối"]
    G -->|80%| K
    K --> L["Beam search với 5 giả thuyết"]
```

## Đầu vào

- [Checkpoint E1 Baseline3](https://drive.google.com/drive/u/0/folders/1tv4tzNseeDAyUAYwmmoE508fkzuxfbBD) gồm `checkpoint_best.pt`, `spm.model` và `dict.shared.txt`. Cả câu nguồn, câu đích và ứng viên Knowledge dùng chung SentencePiece và từ điển của checkpoint.
- `train.cn` và `train.vi` cung cấp các cặp câu để xây kho vector. `knowledge.json` cung cấp cách đọc và nghĩa của từng chữ Hán.
- `test.cn` chứa câu cần dịch. `test.vi` dùng để đối chiếu dữ liệu và chấm điểm. Chỉ tập train được đưa vào FAISS.

## Vector DB

Chạy Fairseq ở chế độ đánh giá với *teacher forcing*. Tại vị trí $t$, Decoder nhận câu nguồn và các token đích chuẩn trước $t$. Với mỗi vị trí khác padding, lưu một cặp key và value.

- **Key** là vector Decoder ngay trước lớp chiếu ra từ vựng. Chuẩn hóa L2 rồi thêm vào FAISS `IndexFlatIP`.
- **Value** là ID token đích đúng tại $t$, lưu trong mảng theo cùng thứ tự với các vector trong FAISS.

Kho có **385.904 vector** từ 17.622 cặp câu, bao gồm các vị trí EOS. Sau khi xây xong, notebook chuyển chỉ mục lên GPU. Cả vector trong kho và vector truy vấn đều được chuẩn hóa L2 nên tích vô hướng bằng độ tương đồng cosine.

## Knowledge

Với mỗi chữ Hán, lấy cách đọc từ `pronunciation_lookup.pronunciations` và nghĩa ngắn từ `lexical_retrieval.entries[].target_term`. Chuyển ứng viên về chữ thường, mã hóa thành chuỗi ID token và loại bỏ chuỗi rỗng, trùng hoặc chứa token chưa biết.

Ở mỗi bước dịch, lấy trung bình cross-attention của các head ở lớp Decoder cuối. Chọn token nguồn có điểm cao nhất sau khi bỏ các token đặc biệt, rồi tra từng chữ Hán trong token đó.

- Với ứng viên một token, thưởng cho láng giềng có cùng ID.
- Với ứng viên nhiều token, nếu phần đầu của ứng viên khớp phần cuối bản dịch đã sinh, thưởng cho token kế tiếp của ứng viên.

Knowledge chỉ điều chỉnh trọng số của các láng giềng đã tìm được. Nếu cả bốn láng giềng đều không khớp, phân phối kNN giữ nguyên.

## Tính xác suất và sinh câu

Mỗi giả thuyết dùng vector Decoder hiện tại để tìm $k$ láng giềng. Với láng giềng $i$, gọi $s_i$ là độ tương đồng cosine, $v_i$ là ID token đích và $K_i$ bằng 1 khi token khớp Knowledge, bằng 0 trong các trường hợp còn lại.

$$
a_i=\exp(s_i/T)(1+\beta K_i)
\qquad
P_{\mathrm{kNN+KN}}(w)=\frac{\sum_{i:v_i=w}a_i}{\sum_{i=1}^{k}a_i}
$$

Với $\beta=1$, mỗi láng giềng khớp được nhân đôi trọng số trước khi chuẩn hóa. Các láng giềng cùng ID đóng góp vào xác suất của cùng một token. Mô hình trộn phân phối này với xác suất gốc của Fairseq.

$$
P_{\mathrm{final}}(w)=(1-\lambda)P_{\mathrm{MT}}(w)+\lambda P_{\mathrm{kNN+KN}}(w)
$$

Beam search cộng $\log P_{\mathrm{final}}$ vào điểm của từng giả thuyết và tiếp tục đến EOS hoặc giới hạn độ dài. SentencePiece giải mã giả thuyết tốt nhất thành câu tiếng Việt.

## Benchmark

[Baseline3.yaml](../../../configs/e3_knowledge_v2/Baseline3.yaml) ghi lại dữ liệu, checkpoint E1, phiên bản thư viện và tham số truy vấn, giải mã. Notebook dùng các giá trị đã chọn trên dev và giữ cố định khi dịch test. Để thay đổi tham số, sửa trực tiếp trong notebook và cập nhật YAML tương ứng.

| Tham số | Giá trị |
|---|---:|
| Số láng giềng $k$ | 4 |
| Nhiệt độ $T$ | 0.05 |
| Trọng số kNN $\lambda$ | 0.2 |
| Mức thưởng Knowledge $\beta$ | 1 |
| Beam size | 5 |

[Module đánh giá](../../evaluation/evaluate.py) đã chấm lại toàn bộ 510 câu test. Tất cả ID, câu nguồn và câu tham chiếu đều khớp với tập test gốc.

| Mô hình | Số câu test | Bản dịch trống | SacreBLEU ↑ | chrF++ ↑ |
|---|---:|---:|---:|---:|
| **Baseline3** | 510 | 0 | **36.5208** | **54.2640** |

Điểm BLEU dùng Moses tiếng Việt (`sacremoses 0.1.1`) trước khi chấm bằng SacreBLEU 2.6.0 với `tokenize=none`, có phân biệt hoa thường. chrF++ dùng văn bản gốc với n-gram ký tự đến bậc 6 và n-gram từ đến bậc 2. [Kết quả chi tiết](../../../metrics/e3_knowledge_v2/Baseline3/test.json) gồm chữ ký metric và SHA-256 của file dự đoán.

## Chấm lại kết quả

Notebook hiển thị điểm khi chạy. File `Baseline3.zip` chứa dự đoán và `review.csv`. Nếu chưa có dự đoán trên máy, giải nén và đặt thư mục `predictions` vào gốc dự án. Chạy lệnh sau từ thư mục gốc để ghi điểm benchmark vào `metrics/e3_knowledge_v2/Baseline3/test.json`.

```bash
python code/evaluation/evaluate.py score predictions/e3_knowledge_v2/Baseline3/test.jsonl --experiment-id e3_knowledge_v2 --run-id Baseline3
```

File `review.csv` chứa 100 câu test đầu tiên để chấm thủ công `ENTITY_ERROR` và `NUMBER_OR_TIME_ERROR`. Hai loại lỗi này chưa được gán nhãn.

## Tham khảo

[Khandelwal và cộng sự, Nearest Neighbor Machine Translation, ICLR 2021](https://arxiv.org/abs/2010.00710) trình bày phương pháp kNN-MT. Baseline3 bổ sung bước dùng Knowledge để tăng trọng số cho các láng giềng phù hợp.
