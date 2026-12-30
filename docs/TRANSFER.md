# V4 có học được khi thiếu hẳn một nguồn tin Việt?

[Thí nghiệm](../dataset_pipeline/transfer.py) · [Lượt 1](TRANSFER_R1.json) · [Lượt 2](TRANSFER_R2.json) · [Lượt 3](TRANSFER_R3.json) · [Kết quả test cũ, giữ nguyên](V4_FOLLOWUP.md)

## Kết quả phát triển

Trong 20 biến thể mới, chỉ **stop_c5** đạt tiêu chí. Loại từ thông dụng ở nhánh từ và giảm C từ 10 xuống 5 giúp Macro-F1 trung bình hai hướng chuyển nguồn tăng từ **52,23% lên 55,86%**. Phần lớn cải thiện đến từ giảm 40 báo nhầm khi thiếu nguồn ham/spam. Khả năng tìm thêm tin dương còn hạn chế. Ở hướng thiếu nguồn gốc, recall chỉ tăng từ 37,88% lên 38,64%.

| Validation | Macro-F1 v4 | Macro-F1 stop_c5 | Báo nhầm v4 → ứng viên | Bỏ sót v4 → ứng viên |
|---|---:|---:|---:|---:|
| Thiếu nguồn gốc | 40,34% | 41,50% | 176 → 171 | 82 → 81 |
| Thiếu nguồn ham/spam | 64,11% | 70,22% | 108 → 68 | 27 → 27 |
| Học chung, Việt gốc | 94,04% | 93,49% | 19 → 19 | 4 → 6 |
| Học chung, Việt ham/spam | 88,68% | 87,98% | 5 → 7 | 21 → 21 |
| Học chung, Anh UCI | 94,73% | 95,08% | 6 → 6 | 10 → 9 |

Hai hàng đầu đo công thức huấn luyện qua hai lần fit riêng. Ba hàng cuối đo mô hình học chung. Hai validation Việt khi học chung đều giảm Macro-F1. Một seed và hai nguồn nhãn gộp chưa đủ để xác nhận cải thiện trên SMS lừa đảo thật ngoài nguồn. Giữ ứng viên ngoại tuyến tại `artifacts/transfer-v4-r3/candidate.joblib` và SHA-256 trong báo cáo lượt 3. Giữ nguyên API, ngưỡng và phiên bản ứng dụng. Để xác nhận cần một nguồn mới có nhãn lừa đảo riêng, có tin hợp lệ đối chứng và độc lập với quá trình chọn cấu hình.

## Dữ liệu đã rà soát

Không tìm được thêm tập SMS lừa đảo tiếng Việt thật có nhãn, đủ căn cứ sử dụng và độc lập với dữ liệu cũ trong các nguồn đã rà. Không thu tin cá nhân. Không gán nhãn suy đoán. Chỉ bổ sung tài nguyên từ vựng cho thí nghiệm.

| Nguồn công khai | Quyết định |
|---|---|
| [Stopwords Vietnamese, Gene Diaz, MIT](https://github.com/stopwords-iso/stopwords-vi/tree/0bf911ed74c5eb15bb6b1ca3b20f0ee390e193e1) | Thử loại 253 từ đơn gồm ít nhất hai ký tự ở nhánh TF-IDF từ. Nhánh ký tự vẫn thấy toàn văn đã che. Lưu kèm giấy phép tại máy nghiên cứu. |
| [Mẫu 300 tin của Trần Nguyễn Thái Tuấn, CC BY 4.0](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_phishing_sample/tree/ae3a870ca96386725d88337b897cef0ca73ac0d6) | Thiếu nhãn. 214/300 dòng trùng khóa nội dung đã che với kho tham chiếu trước UCI. Phần còn lại chưa được xác minh độc lập. Loại toàn bộ. |
| [Vietnamese Email Spam Detection Dataset, phcbihu, v1, CC BY 4.0](https://www.kaggle.com/datasets/phcbihu/vietnamese-email-spam-detection-dataset/versions/1) | 50.000 dòng, 3.027 nội dung khác nhau, còn 289 sau khi thay mỗi dãy chữ số bằng một ký hiệu. Thiếu mô tả thu thập và khác kênh SMS. Chỉ kiểm kê cục bộ. |
| [VNPhish, CC BY-NC 4.0](https://huggingface.co/datasets/wikiepeidia/vnphish-dataset/tree/06412ab3d6104d70eca6a692526ca57ec113a3f3) và [vi-scam-bench, MIT](https://huggingface.co/datasets/Tiendat88/vi-scam-bench/tree/eaf7914c3fa31f17a6ba8474466d1c2a96e74590) | Thẻ dữ liệu mô tả tin do AI tạo. Không đưa vào phép đo. |
| [All-scam-spam, FredZhang7, Apache 2.0](https://huggingface.co/datasets/FredZhang7/all-scam-spam/tree/802cef358a0a0a9f7582fb96ff262b57a398ee17) | Chỉ có nội dung và nhãn spam. Không xác định chắc chắn ngôn ngữ, kênh và nguồn gốc từng dòng. Loại. |

## Phương pháp

Dùng lại [train và validation v4](BILINGUAL.md), seed 42, nhãn dương gộp rác/lừa đảo ở nguồn Việt gốc và spam ở nguồn thứ hai. Mỗi lần đổi nguồn đều fit mới cả từ vựng, IDF và hồi quy logistic. Chỉ dùng nội dung tham chiếu cũ để đối chiếu trùng và tái lập bản chia UCI. Không chạy dự đoán trên các tập test hay dùng nhãn test để chọn cấu hình.

- **Thiếu nguồn gốc** dùng 2.134 nhóm train ham/spam và 2.899 nhóm train Anh, đo trên 452 tin validation Việt gốc.
- **Thiếu nguồn ham/spam** dùng 1.357 tin train Việt gốc và 2.899 nhóm train Anh, đo trên 712 nhóm validation ham/spam. Tập này và tập xác nhận có cùng kích thước nhưng khác nhóm.
- **Học chung** dùng cả ba tập train và đo riêng ba validation. Mốc học chung là trọng số v4 đã xác minh. Hai mốc chuyển nguồn là mô hình dựng lại theo công thức v4 khi bỏ từng nguồn.

Ngưỡng nhị phân cố định 0,5. Chỉ giữ ứng viên khi trung bình đều Macro-F1 hai hướng chuyển nguồn tăng, recall nhãn dương ở cả hai hướng không giảm, không có vector rỗng và không phép đo nào trong năm phép đo giảm quá 1 điểm phần trăm Macro-F1. Chọn trung bình chuyển nguồn cao nhất trong số đạt. Cả ba lượt dùng chung validation nên kết quả chỉ có giá trị phát triển.

Lượt 1 thử bỏ từ thông dụng (`stop`), tách dấu Unicode (`fold`, giữ nguyên đ), giới hạn n-gram trong biên từ (`wb`) và các kết hợp. Lượt 2 dựa trên validation lượt 1, thử biên từ khi giữ dấu, ký tự 2–5 thay cho 3–5 (`char2`), thay C từ 10 thành 3 hoặc 30 và nhân đôi trọng số từng nhánh (`char2x` hoặc `word2x`). Nhánh từ dùng 1–2 gram, hồi quy logistic cân bằng lớp. Các biến thể thay đổi cách biểu diễn, không tạo thêm tin.

## Phân tích lỗi trên validation

Trong phép đo thiếu nguồn gốc, mô hình theo công thức v4 báo nhầm 175/305 tin âm dài và 1/15 tin âm ngắn. Với nguồn ham/spam bị loại khỏi train, mô hình bỏ sót 20/35 tin dương ngắn và 7/36 tin dương dài. Tin ngắn có tối đa 60 ký tự sau che. Nhóm `marked` gồm tin thay đổi sau khi bỏ dấu tổ hợp Unicode. Số trong từng nhóm chỉ mô tả phân bố lỗi, không chứng minh độ dài hay dấu gây lỗi.

- Lượt 1, bỏ từ thông dụng giảm báo nhầm từ 108 xuống 64 trên ham/spam, phần lớn nhờ tin ngắn có dấu (62 xuống 27). Đổi lại, số tin dương bị bỏ sót tăng từ 27 lên 29. Bỏ dấu cả hai nhánh khiến báo nhầm trên nguồn gốc tăng từ 176 lên 235 khi nguồn này vắng mặt.
- Lượt 2, loại từ thông dụng và đặt C=3 giảm số bỏ sót từ 82 xuống 80 và từ 27 xuống 25. Tuy nhiên Macro-F1 học chung trên ham/spam giảm từ 88,68% xuống 87,64%, vượt giới hạn một điểm phần trăm. Tăng gấp đôi trọng số nhánh từ với danh sách từ loại giúp giảm báo nhầm nhưng giảm recall ở cả hai hướng.
- Lượt 3 chỉ thay C trong cấu hình bỏ từ thông dụng, thử 1, 2, 4, 5 và 7. C nhỏ làm tăng mức phạt hệ số lớn của hồi quy logistic. Dừng sau lượt này để giới hạn việc chọn nhiều lần trên cùng validation.

## Tái lập

Dùng môi trường và các tệp riêng như [v4](BILINGUAL.md). Trong `data/external/`, lưu hai tệp `stopwords-vi.txt` và `LICENSE` của commit đã dẫn với tiền tố `vi-lex-`, tệp `sample_300.csv` và gói Kaggle nguyên bản `vi-email-v1.zip`. Mã kiểm tra SHA-256 trước khi đọc. Không truy cập link trong văn bản.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$py = 'artifacts/.phobert-env/Scripts/python.exe'
& $py -m dataset_pipeline.transfer
& $py -m dataset_pipeline.transfer --stage 2
& $py -m dataset_pipeline.transfer --stage 3
```

Mỗi lượt từ chối ghi đè thư mục kết quả tương ứng trong `artifacts/transfer-v4`, `artifacts/transfer-v4-r2` hoặc `artifacts/transfer-v4-r3`. Bản clone công khai kiểm tra phép tính và điều kiện chọn bằng `python -m pytest -q dataset_pipeline/tests`. Git chỉ lưu báo cáo tổng hợp.
