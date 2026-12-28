# Thí nghiệm tuần 9–10 với PhoBERT

[Notebook Colab](../notebooks/02_phobert_finetuning.ipynb) và [chương trình huấn luyện](../dataset_pipeline/phobert.py) dùng cùng quy trình. PhoBERT-base do VinAI công bố, dựa trên RoBERTa và tiền huấn luyện trên văn bản tiếng Việt đã tách từ. VnCoreNLP RDRSegmenter được dùng trước tokenizer theo khuyến nghị của tác giả. [Bài báo PhoBERT](https://aclanthology.org/2020.findings-emnlp.92/), [hướng dẫn chính thức của VinAI](https://github.com/VinAIResearch/PhoBERT#notes).

## Bản chia và phương pháp

- Phiên bản `vs-public-sms-v1` dùng SHA-256 `385792fe9a344a597e8c19412586d495df99d4c01448b18cd50657f3f47a3f31`. Có 1.357 mẫu train, 452 validation và 454 test. Tập test gồm 322 tin hợp lệ và 132 tin mang nhãn gộp **rác hoặc lừa đảo**.
- Chương trình đọc cột `split` đã cố định trong CSV. Nó xác minh SHA-256, phân bố nhãn và số nhóm theo manifest, chặn một nhóm xuất hiện ở nhiều tập và từ chối báo cáo baseline khác bản chia.
- PhoBERT-base dùng revision `ce23bbd954438fd5299906435183a8f9c93d009a`. Checkpoint được tải từ phiên Hugging Face đã cấp quyền rồi nạp từ thư mục cục bộ. SHA-256 của `pytorch_model.bin` đã tải là `a0b0f0912c710147fbaac015b0a4011216a0061a56c03b840b639e40d3bb49cc`. VnCoreNLP dùng revision `62bbc58fe5d113c898eae112656be97dcf50b3a0`. Tách từ cục bộ và giới hạn 128 token.
- Lần chạy cập nhật encoder và đầu phân loại trong ba epoch, batch 8, AdamW với learning rate 0,00002, weight decay 0,01, 51 bước warmup và seed 42. Chọn epoch có macro F1 validation cao nhất trước khi đánh giá test.
- Bản hiện tại có `colab_allowed: false` vì chưa rà soát thủ công toàn bộ nội dung sau ẩn danh. Notebook kiểm tra quyền từ manifest trước khi yêu cầu CSV. Với bản này, dùng lệnh chạy cục bộ bên dưới.

## Kết quả đo được

Đã fine-tune PhoBERT-base trên RTX 4050 Laptop GPU với PyTorch 2.8.0+cu128, Transformers 4.57.3 và huấn luyện hỗn hợp bfloat16. Artifact TF-IDF + Logistic Regression được chạy lại trên cùng 454 tin test và tái lập kết quả đã lưu.

| Epoch | Loss trên train | Macro F1 trên validation |
| --- | ---: | ---: |
| 1 | 0,3770 | 92,69% |
| 2 | 0,1218 | 93,98% |
| **3 (được chọn)** | **0,0744** | **94,32%** |

| Chỉ số test | TF-IDF + Logistic Regression | PhoBERT | Chênh lệch (điểm phần trăm) |
| --- | ---: | ---: | ---: |
| Accuracy | 94,93% | 96,92% | +1,98 |
| Macro F1 | 93,90% | 96,28% | +2,38 |
| Precision rác/lừa đảo | 90,37% | 94,03% | +3,66 |
| Recall rác/lừa đảo | 92,42% | 95,45% | +3,03 |
| F1 rác/lừa đảo | 91,39% | 94,74% | +3,35 |

Chênh lệch được tính trước khi làm tròn.

| Nhãn thật | Baseline dự đoán hợp lệ | Baseline dự đoán rác/lừa đảo | PhoBERT dự đoán hợp lệ | PhoBERT dự đoán rác/lừa đảo |
| --- | ---: | ---: | ---: | ---: |
| Hợp lệ | 309 | 13 | 314 | 8 |
| Rác hoặc lừa đảo | 10 | 122 | 6 | 126 |

PhoBERT giảm cảnh báo nhầm từ 13 xuống 8 và giảm bỏ sót từ 10 xuống 6 tin.

| Loại nhóm trong tập test | Số nhóm | Số tin | Nhóm có lỗi (baseline / PhoBERT) | Tin phân loại sai (baseline / PhoBERT) |
| --- | ---: | ---: | ---: | ---: |
| Một tin | 355 | 355 | 18 / 13 | 18 / 13 |
| Nhiều tin | 34 | 99 | 2 / 1 | 5 / 1 |

| Độ trễ CPU | Baseline | PhoBERT |
| --- | ---: | ---: |
| Median | 1,16 ms | 76,27 ms |
| P95 | 1,64 ms | 115,82 ms |

Đo độ trễ ở batch một trên cùng 32 tin validation sau ba lượt làm nóng. Thời gian PhoBERT gồm tách từ, tokenize và suy luận. Thời gian baseline gồm TF-IDF và suy luận. Kết quả phản ánh một lần chạy với seed 42 trên bản chia hiện tại. Các chỉ số áp dụng cho nhãn gộp **rác hoặc lừa đảo**. Đánh giá lừa đảo riêng cần dữ liệu có nhãn và bằng chứng tương ứng.

## Chạy lại cục bộ

Cần Java, Python và PyTorch 2.6 trở lên. Đối với máy có GPU NVIDIA, chọn bản PyTorch CUDA tương thích. Đăng nhập Hugging Face bằng tài khoản đã chấp nhận điều kiện truy cập của kho chính thức. Có thể dùng thư mục checkpoint PhoBERT-base hợp lệ đã tải bằng tùy chọn `--checkpoint-dir`. [Checkpoint PhoBERT-base](https://huggingface.co/vinai/phobert-base).

```powershell
python -m pip install -r dataset_pipeline/requirements-phobert.txt
python -m dataset_pipeline.phobert data/releases/vs-public-sms-v1 artifacts/vs-public-sms-v1-baseline/baseline_metrics.json artifacts/vs-public-sms-v1-phobert-recheck --checkpoint-dir artifacts/checkpoints/phobert-base-ce23bbd --baseline-model artifacts/vs-public-sms-v1-baseline/text_baseline.joblib
```

Chọn thư mục đầu ra mới khi chạy lại. Kết quả lần chạy này nằm tại `artifacts/vs-public-sms-v1-phobert/phobert_metrics.json`. Checkpoint epoch 3 nằm tại `artifacts/vs-public-sms-v1-phobert/checkpoint/`. Cả hai đều được lưu cục bộ ngoài Git.
