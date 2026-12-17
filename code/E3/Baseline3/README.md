# E3 – Baseline 3 | Context-aware Dual-Datastore kNN-MT

**Trạng thái:** Đề xuất thực nghiệm · **Hướng dịch:** Hán cổ → Tiếng Việt

## 1. Mục tiêu

Khi Fairseq dịch đến một vị trí khó, những câu đã dịch trong tập train có thể gợi ý token tiếp theo. Thực nghiệm này kiểm tra liệu các ví dụ trong `Knowledge_v2` có giúp mô hình chọn đúng từ hơn sau khi đã tham khảo tập train hay không.

Phương pháp giữ nguyên kiến trúc, trọng số, tokenizer và từ điển của **E1 – Baseline 3**. Phần bổ sung hoạt động trong lúc dịch, trước khi Beam Search xếp hạng các phương án tiếp theo. Nhóm không cần huấn luyện lại Transformer.

## 2. Vì sao cần hai kho dữ liệu?

| Kho | Nguồn dữ liệu | Vai trò |
| --- | --- | --- |
| Train Datastore | 19.218 cặp câu Hán cổ – Việt từ tập train của *Đại Việt Sử ký toàn thư* | Cung cấp cách dịch từng xuất hiện trong văn bản lịch sử cùng miền |
| Knowledge Datastore | Các cặp `nom` – `quocngu` trong `Knowledge_v2` sau khi lọc | Bổ sung ví dụ về cách dùng ký tự trong những ngữ cảnh khác |

Một ký tự có thể mang nhiều nghĩa. Chẳng hạn, `月` có thể chỉ “mặt trăng” hoặc “tháng”. Trong câu ghi ngày tháng, chọn nghĩa mặc định “mặt trăng” có thể làm sai thông tin thời gian.

Các ví dụ Nôm – Quốc ngữ cũng có thể khác cách diễn đạt của sử liệu Hán cổ. Tách hai kho giúp điều chỉnh riêng mức ảnh hưởng của từng nguồn và bỏ qua kho Knowledge khi không tìm được ví dụ phù hợp.

## 3. Chuẩn bị dữ liệu một lần

1. **Trích xuất và lọc ví dụ.** Đọc `character_coverage.canonical_entries[].senses[].examples[]`. Theo thống kê ban đầu, có 17.904 cặp phân biệt sau khi loại trùng. Kiểm tra độ phù hợp với văn bản lịch sử, tỷ lệ token lạ (`<unk>`) và nguy cơ trùng dữ liệu đánh giá. Ghi lại số cặp còn lại sau mỗi bước.
2. **Tạo hai kho vector.** Chạy từng cặp câu qua checkpoint E1 ở chế độ suy luận. Tại mỗi vị trí, cung cấp phần bản dịch đúng đứng trước token cần dự đoán (*teacher forcing*). Lưu vector trạng thái Decoder làm khóa và ID của token đúng tiếp theo làm giá trị. Bỏ qua padding.
3. **Tạo chỉ mục tìm kiếm.** Dùng FAISS để tìm vector gần nhau. Với kho Knowledge, lưu thêm `example_id` để liên kết từng vector với ví dụ gốc. Lập chỉ mục BM25 trên phần `nom` theo từng ký tự và cặp ký tự liền nhau.

Hai kho sử dụng cùng một lớp Decoder để trích xuất vector. Chỉ tập train và các ví dụ Knowledge đã lọc được đưa vào kho. Không dùng bản dịch tham chiếu của dev hoặc test để tạo dữ liệu truy xuất.

## 4. Mô hình dịch một câu như thế nào?

Giả sử câu nguồn là `王命將伐宋。` và một phương án dịch đang có phần đầu là **“Vua sai tướng …”**. Mô hình cần tính xác suất cho token tiếp theo.

### Bước 1 – Chọn ví dụ liên quan bằng BM25

BM25 tìm các ví dụ có cụm ký tự gần với câu nguồn, chẳng hạn `王命` hoặc `伐宋`. Giữ tối đa M ví dụ đạt ngưỡng liên quan và lấy các vector tương ứng qua `example_id`. Bước này chạy **một lần cho mỗi câu nguồn**.

### Bước 2 – Tìm k ngữ cảnh gần nhất

Ở **mỗi bước sinh token**, Decoder tạo một vector từ câu nguồn và phần tiếng Việt đã sinh. Dùng vector này để tìm k ngữ cảnh gần nhất trong từng kho. Kho train được tìm trên toàn bộ dữ liệu, còn kho Knowledge chỉ được tìm trong nhóm ví dụ đã chọn ở bước 1.

Mỗi ngữ cảnh tìm được đi kèm một token đúng đã lưu. Ngữ cảnh càng gần càng có trọng số cao. Cộng trọng số của các kết quả có cùng token rồi chuẩn hóa để thu được xác suất từ mỗi kho.

### Bước 3 – Kết hợp xác suất trước Beam Search

Ví dụ dưới đây giả sử mỗi từ là một token. Trong thực tế, SentencePiece có thể tách một từ thành nhiều token. Các số liệu chỉ dùng để minh họa.

| Token tiếp theo | Fairseq | Kho train | Kho Knowledge | Sau khi kết hợp |
| --- | ---: | ---: | ---: | ---: |
| đánh | 25% | 60% | 70% | **44,5%** |
| đi | 40% | 10% | 5% | 24,0% |
| phạt | 20% | 30% | 25% | 24,0% |
| Các token khác | 15% | 0% | 0% | 7,5% |

Với trọng số lần lượt là 50%, 30% và 20%, xác suất của “đánh” tăng từ 25% lên 44,5%. Beam Search dùng xác suất mới để cập nhật điểm tích lũy của từng phương án dịch. Bước 2 và 3 lặp lại cho đến khi quá trình dịch kết thúc.

Công thức tổng quát cho mỗi token là

$$
P_{\mathrm{final}} = (1-\lambda-\beta)P_{E1} + \lambda P_{\mathrm{train}} + \beta P_{\mathrm{knowledge}}
$$

Hai trọng số λ và β không âm, tổng không vượt quá 1. Nếu không có ví dụ Knowledge phù hợp, đặt β = 0. Khi cả hai trọng số bằng 0, hệ thống quay về phân phối xác suất của E1.

## 5. Kế hoạch đánh giá

| Cấu hình | Nguồn hỗ trợ Fairseq | Câu hỏi cần kiểm chứng |
| --- | --- | --- |
| E1 – Baseline 3 | Không dùng kho ngoài | Chất lượng dịch ban đầu ra sao? |
| E3.1 | Kho train | kNN trên tập train giúp ích bao nhiêu so với E1? |
| E3.2 | Kho train và toàn bộ kho Knowledge đã làm sạch | Bổ sung Knowledge có cải thiện kết quả so với E3.1? |
| E3.3 – Phương pháp chính | Hai kho, có lọc ví dụ Knowledge bằng BM25 | Lọc theo câu nguồn có giảm lỗi so với E3.2? |

Thử ban đầu với M = 50, k = 8, λ = 0,3 và β = 0,2. Chọn tham số trên tập dev. Khi so sánh E3.2 với E3.3, giữ nguyên các tham số chung để tách riêng tác động của BM25.

Đánh giá trên cùng **510 câu test** bằng SacreBLEU và chrF++ theo cấu hình E1. Trên cùng 100 câu đã chọn để phân tích thủ công, so sánh thêm lỗi thực thể (`ENTITY_ERROR`) và lỗi số liệu hoặc thời gian (`NUMBER_OR_TIME_ERROR`).

Lưu dự đoán và điểm số theo định dạng E1/E2, kèm cấu hình truy xuất và thông tin checkpoint để có thể chạy lại từng thực nghiệm.

## Tài liệu tham khảo

- [Nearest Neighbor Machine Translation](https://arxiv.org/abs/2010.00710) – Khandelwal và cộng sự, ICLR 2021.
- [Subset Retrieval Nearest Neighbor Machine Translation](https://aclanthology.org/2023.acl-long.10/) – ACL 2023.
