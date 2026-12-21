# SinoBridge-MT

Đồ án SN08 dịch Hán cổ sang tiếng Việt trên *Đại Việt Sử ký toàn thư*.
[Đặc tả SN08](https://drive.google.com/file/d/1CRtAp7yDeL36z0vBdYRwfG-6glMYX6br/view) · [Dữ liệu và cách tái lập](DATASET.md) · [Mã nguồn](code/README.md) · [Khai báo sử dụng AI](AI_USAGE.md)

## Kết quả trên test v1

Mỗi hệ thống trong bảng được chấm trên cùng 510 câu test. Bộ chấm chung dùng SacreBLEU với Moses tiếng Việt và chrF++.
Xem [bảng E1 và E2](metrics/sn08_v1_e1_e2_comparison.csv) và [đối chiếu E3 Baseline_2 với E1](metrics/e3_knowledge_v2/baseline_2_v1/comparison.csv).

| Thí nghiệm | SacreBLEU | chrF++ |
| --- | ---: | ---: |
| E1 · Fairseq baseline1 | 24,0018 | 43,8775 |
| E1 · Fairseq baseline2 | 5,3441 | 25,3904 |
| E1 · Fairseq baseline3 | 36,1926 | 54,2585 |
| E2 · Qwen3-8B QLoRA | **42,0324** | **59,4538** |
| E2 · Qwen3-8B zero-shot | 5,5964 | 28,2903 |
| E2 · Gemma 2 9B IT zero-shot | 5,3731 | 29,0810 |
| E2 · Llama 3.1 8B Instruct zero-shot | 3,3027 | 24,3016 |
| E3 · Baseline_2 · Fairseq và Knowledge_v2 | 36,3718 | 54,4138 |

## Tái lập

- **Dữ liệu** — [Quy tắc xử lý](DATASET.md) và [cấu hình split](configs/data.json). V1 giữ nguyên 510 câu dev và 510 câu test.
- **E1** — [Fairseq](code/fairseq/) và [metrics](metrics/e1_fairseq/).
- **E2** — [Hướng dẫn chạy, checkpoint và phân tích](docs/E2.md), [fine-tuning](code/llm_finetuning.ipynb) và [benchmark](code/llm_benchmark.ipynb).
- **E3 Baseline_2** — [Phương pháp, kết quả và giới hạn](code/E3/Baseline_2/README.md), [cấu hình thực nghiệm](configs/e3_knowledge_v2/Baseline_2.yaml) và [điểm test](metrics/e3_knowledge_v2/baseline_2_v1/test.json).
- **Đánh giá** — [Định dạng JSONL](predictions/README.md), [bộ chấm](code/evaluation/evaluate.py) và [metrics](metrics/README.md).

Giữ dữ liệu gốc, các bản dịch kèm tham chiếu và trọng số trong phạm vi được cấp quyền. Repo lưu mã, cấu hình, log và điểm tổng hợp.
