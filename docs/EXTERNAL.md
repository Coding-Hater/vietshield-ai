# Đánh giá ngoài nguồn huấn luyện

[English overview](../README.en.md) · [Dữ liệu v2](DATA_CARD.md) · [Kết quả cùng nguồn](STUDY.md)

## SMS

**Câu hỏi nghiên cứu.** Khi giữ nguyên mô hình phân loại rác hoặc lừa đảo, kết quả thay đổi ra sao trên các nguồn khác? Mục đích là kiểm tra mức độ chuyển giao. Không dùng các mẫu này để fit, chọn checkpoint, hiệu chỉnh điểm hoặc chỉnh ngưỡng.

Ở [thí nghiệm v3 tiếp theo](ADAPTATION.md), toàn bộ thormia và 500 nhóm ham/spam đã đo ở đây vẫn được giữ riêng. V3 học từ các nhóm ham/spam khác cùng nguồn. So sánh v3 với v2 trên cùng tập xác nhận mới, tránh lấy hiệu giữa hai bảng có mẫu khác nhau.

**Cập nhật về nguồn thormia.** [Kho gốc Thormia](https://github.com/Thormia/Vietnamese-Scam-Message-Detection) mô tả dữ liệu do AI tạo. Chưa đối chiếu được từng dòng với bản đóng gói VI Fraud Bench. Giữ kết quả dưới đây để truy vết phép đo cũ, không coi đây là bằng chứng trên SMS thực. [Đợt đánh giá nhiều seed](MULTISEED.md) loại toàn bộ nguồn này và dùng các trích dẫn có nguồn riêng.

### Nguồn và điều kiện sử dụng

| Tập | Phạm vi sử dụng | Điều cần lưu ý |
|---|---|---|
| [VI Fraud Bench, ngovanhh, v2](https://www.kaggle.com/datasets/ngovanhh/vi-fraud-bench-vi/versions/2) | Chỉ dùng 401 dòng `ext_thormia.jsonl` mang nguồn `thormia_scam_sms`. Nhãn y = 1 là scam, y = 0 là benign theo bên đóng gói. | CC0 áp dụng cho bản đóng gói theo README của tác giả. Chưa xác minh độc lập giấy phép từng nguồn gốc, quá trình tuyển mẫu hay nhãn. Chỉ phân tích cục bộ, không phân phối lại bản ghi. |
| [Vietnamese SMS Spam Detection Dataset, Trần Minh Mẫn, v1](https://www.kaggle.com/datasets/trnminhmn/vietnamese-sms-spam-detection-dataset/versions/1) | `vi_dataset.csv` gồm 5.819 dòng. Chỉ xét ham và spam, bỏ 250 dòng mang nhãn 1 do tác giả mô tả là giống spam. | Trang nguồn ghi Open Database License và Database Contents License. Chưa xác minh cách thu thập, tỷ lệ dịch hoặc nguồn phát sinh của từng SMS. Không suy diễn nhãn spam là lừa đảo. |

Hai tập ngoài đến từ hai gói dữ liệu khác. Chưa có đủ bằng chứng để gọi chúng là mẫu SMS thực địa độc lập đã thẩm định. Đặc biệt, tệp thormia có 78 dòng vừa mang y = 1 vừa ghi loại “Đời thường”. Giữ nhãn nhị phân đã công bố và không dùng trường loại để phân tích hình thức lừa đảo. Hai phép đo có đích dự đoán khác nhau nên không cộng chung hoặc tính trung bình.

**Các nguồn bị loại trước khi đo.**

- Hai bản [kienlovc](https://huggingface.co/datasets/kienlovc/vietnamese_sms_dataset/tree/0369edd3243e41267f0f12f6bb8c99bc1b72f2b2) và [zhuceshiyon111](https://huggingface.co/datasets/zhuceshiyon111/vietnamese_sms_dataset/tree/323e07abfe725ca314aa324f71c1c5e69e7e2cae) có SHA-256 của CSV giống hệt nguồn gốc. [Mẫu 300 SMS](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_phishing_sample/tree/ae3a870ca96386725d88337b897cef0ca73ac0d6) chỉ có mã và nội dung.
- Trong VI Fraud Bench, 214/300 dòng của `ext_phishvn.jsonl` trùng khóa mẫu câu sau che với nguồn huấn luyện ban đầu. Loại cả tệp. Bỏ qua các tập thoại, tập trộn và dữ liệu tự tạo. Tệp này khác bộ **PhishVN URL** bên dưới.

### Cách lấy mẫu

1. Đóng băng TF-IDF và PhoBERT v2 seed 42. Xác minh mã băm của bộ nguồn 2.991 SMS, từng tệp ngoài và trọng số. Chỉ đọc đúng thành viên ZIP đã định, không giải nén ra đĩa. Giữ dữ liệu và trọng số ngoài Git.
2. Với mỗi nguồn ngoài riêng biệt, bỏ nhãn chưa chắc chắn, tin rỗng, tin dài hơn 2.000 ký tự và tin bị bước che v2 từ chối. Không gửi tin hoặc URL đi đâu. Dùng toàn bộ 2.991 SMS gốc để so trùng, kể cả các bản đã loại khi tạo v2.
3. Nối các mẫu cùng mã nhóm nguồn, cùng khóa văn bản đã che, cùng mẫu câu hoặc có Jaccard trên tập trigram ký tự ≥ 0,85 với mẫu câu dài từ 24 ký tự. Loại cả thành phần liên thông chạm nguồn gốc, rồi bỏ nhóm có nhãn mâu thuẫn. Cách này vẫn có thể bỏ sót diễn đạt lại, cùng chiến dịch hoặc bản dịch.
4. Mỗi nhóm giữ một tin có giá trị SHA-256 nhỏ nhất của chuỗi `42|<văn bản đã che>`. Sắp xếp cùng quy tắc, lấy tối đa 500 nhóm mỗi nguồn để giới hạn chi phí CPU. Không cân bằng theo nhãn, không chọn theo kết quả. Đơn vị đo là đại diện nhóm. Nếu baseline không có đặc trưng, ghi số bị từ chối và loại khỏi cặp so sánh.
5. Chạy hai hàm suy luận đang phục vụ trên cùng tin. Ma trận có hàng là nhãn nguồn, cột là dự đoán, thứ tự âm rồi dương. Cả hai dùng mốc nhị phân 0,5. Báo cáo riêng số tin âm và dương ở ba mức rủi ro theo [ngưỡng đã khóa](DECISIONS.md).

### Kết quả ở mốc phân loại 0,5

| Nguồn | Mô hình v2 | TN | FP | FN | TP | Precision | Recall | Macro-F1 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| thormia | TF-IDF | 49 | 152 | 39 | 127 | 45,52% | 76,51% | 45,49% |
| thormia | PhoBERT | 191 | 10 | 74 | 92 | 90,20% | 55,42% | 75,32% |
| ham/spam | TF-IDF | 41 | 411 | 14 | 34 | 7,64% | 70,83% | 14,98% |
| ham/spam | PhoBERT | 408 | 44 | 37 | 11 | 20,00% | 22,92% | 56,16% |

- **thormia** còn 367 đại diện từ 401 dòng sau khi loại 21 dòng liên quan nguồn cũ và 13 dòng cùng nhóm. Có 201 mẫu âm và 166 mẫu dương.
- **ham/spam** còn 4.060 nhóm từ 5.819 dòng. Loại 250 nhãn chưa rõ, 449 tin rỗng hoặc quá dài, 146 tin không qua bước tiền xử lý, 209 dòng trong nhóm mâu thuẫn nhãn và 705 dòng dư trong nhóm. Không có nhóm chạm nguồn cũ theo quy tắc. Trong 500 đại diện được chọn có 452 mẫu âm và 48 mẫu dương.

Trên ham/spam, luôn chọn lớp âm sẽ đúng 452/500 (90,4%). PhoBERT đúng 419/500 (83,8%) và phát hiện 11/48 tin spam. Accuracy riêng lẻ che khuất số bỏ sót và tác động của mất cân bằng lớp. Trên thormia, PhoBERT có Macro-F1 cao hơn nhưng bỏ sót nhiều hơn baseline. Không nên chặn tin tự động.

### Nếu tính cả khuyến nghị xác minh ở mức trung bình

| Nguồn | Mô hình | Báo nhầm / số âm | Bỏ sót / số dương |
|---|---|---:|---:|
| thormia | TF-IDF | 184/201 | 26/166 |
| thormia | PhoBERT | 72/201 | 37/166 |
| ham/spam | TF-IDF | 439/452 | 6/48 |
| ham/spam | PhoBERT | 230/452 | 23/48 |

Với PhoBERT trên thormia, tính mức trung bình giúp giảm số bỏ sót từ 74 xuống 37, đồng thời tăng báo nhầm từ 10 lên 72. Ngưỡng validation v2 không bảo đảm cùng tỷ lệ lỗi khi đổi nguồn. [Số liệu tổng hợp](EXTERNAL_SMS.json) · [Mã đo](../dataset_pipeline/external_sms.py)

### Kiểm tra vì sao baseline báo nhầm nhiều

Sau khi xem kết quả, chạy lại TF-IDF theo lô bằng `classifier.predict` trên văn bản đã che. Cả ba ma trận khớp với đường suy luận từng tin. [Đối chiếu](EXTERNAL_AUDIT.json) · [Mã phân tích](../dataset_pipeline/external_audit.py)

| Chỉ xét tin có nhãn âm | Độ dài trung vị sau che | Trung vị tỷ lệ cụm ký tự đã gặp | Có dấu che URL | Báo nhầm |
|---|---:|---:|---:|---:|
| Test v2 | 217,5 ký tự | 96,83% | 163/322 | 13/322 |
| thormia | 43 ký tự | 73,96% | 2/201 | 152/201 |
| ham/spam | 40 ký tự | 74,12% | 6/452 | 411/452 |

Với mỗi SMS, đếm cụm ký tự 3–5 phân biệt có trong từ điển train rồi chia cho tổng số cụm phân biệt của tin. Các mẫu âm bên ngoài ngắn hơn và có độ phủ từ vựng thấp hơn. Hệ số chặn của Logistic Regression là +0,8795. Nếu tổng đóng góp TF-IDF không đủ âm để bù hệ số này, mô hình chọn lớp dương. Độ phủ thấp tự nó không quyết định dấu của tổng đóng góp. Đây là giả thuyết sau quan sát, cần kiểm tra ở tập phát triển khác với độ dài và ngữ cảnh được kiểm soát. Không đổi ngưỡng để bù cho kết quả trên hai bộ này.

### Tái lập SMS

Tải hai ZIP đúng phiên bản ở bảng trên. Đặt nguyên gói theo đường dẫn bên dưới. Dùng bản [CSV gốc](BASELINE_REPORT.md), môi trường Python và trọng số đã xác minh theo [hướng dẫn thí nghiệm](EXPERIMENTS.md). Chạy từ gốc repository.

```text
data/external/vietnamese-sms-a90e2bd/full_dataset.csv
data/external/vi-fraud-bench-vi/source.zip
data/external/vietnamese-sms-spam-detection-dataset/source.zip
```

```powershell
$env:VIETSHIELD_PHOBERT_PYTHON = (Resolve-Path artifacts/.phobert-env/Scripts/python.exe).Path
python -m dataset_pipeline.external_sms
python -m dataset_pipeline.external_audit
```

Muốn kiểm định thực địa, cần một đợt thu thập mới có quyền nghiên cứu, ngày nhận và nguồn xác nhận. Hai người gán nhãn độc lập thành hợp lệ, quảng cáo, lừa đảo có bằng chứng hoặc chưa chắc. Giữ nhãn trước phân xử để tính mức đồng thuận, ghi lý do phân xử và khóa tập trước khi xem dự đoán. Xem [quy trình dữ liệu](DATASET.md).

## URL

Đánh giá cố định `url-rules-v2` trên [PhishVN v3.1.1, Mendeley Data v5](https://doi.org/10.17632/b97hxbxtpd.5), CC BY 4.0. Ghi nguồn T. N. Vu, [Data in Brief 68, 113195](https://doi.org/10.1016/j.dib.2026.113195). Dữ liệu gốc của phần đo gồm cảnh báo và danh mục tin cậy của Tín Nhiệm Mạng cùng các miền từ Tranco. Chỉ xuất thống kê dẫn xuất.

Dùng cột `url` như được cung cấp cho mọi bản ghi thuộc kênh URL của hai tầng gold và silver. Không mở địa chỉ, tra DNS, theo chuyển hướng, thêm giao thức hoặc dùng đặc trưng trang. Trong 53.116 dòng, loại 34.119 dòng bronze và 4 dòng kênh social. Tập quy tắc chưa được huấn luyện trên PhishVN, vì vậy phép đo dùng toàn bộ phần đủ điều kiện, không giới hạn ở split test của tác giả. Đếm theo dòng. Mỗi dòng có trọng số bằng nhau, các miền có thể lặp.

| Tầng | TN | FP | FN | TP | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| Gold | 6.064 | 1.841 | 1.410 | 276 | 13,04% | 16,37% |
| Silver | 8.428 | 77 | 824 | 73 | 48,67% | 8,14% |
| Chung | 14.492 | 1.918 | 2.234 | 349 | 15,39% | 13,51% |

Mức trung bình hoặc cao được tính là cảnh báo. Không có dòng bị từ chối. Luật bỏ sót 2.234 trong 2.583 dòng phishing và báo nhầm 1.918 trong 16.410 dòng lành. **Không dùng kết quả thấp để quyết định mở trang.** Nguồn từ các danh mục khác nhau và nhiều dòng không ghi giao thức, do đó luật HTTP không áp dụng được trên các dòng này. Chưa đủ bằng chứng để quy nguyên nhân cho từng quy tắc.

Tải `PhishVN_v3.1.1_open.zip` từ DOI trên về `data/external/`. Dùng môi trường backend chạy `python backend/evaluate_urls.py` ở gốc dự án. Mã kiểm tra SHA-256 trước khi đọc tệp CSV. [Chi tiết theo tầng và mức cảnh báo](EXTERNAL_URL.json) · [Mã đo](../backend/evaluate_urls.py)

## OCR

**Kiểm tra kỹ thuật trên giao diện.** Dùng sáu ảnh chụp trong [thư mục demo](demo/), mỗi tiêu đề chỉ tính một lần. Vùng cắt và chuỗi tham chiếu lấy từ giao diện được ghi trong [mã đo](../backend/evaluate_ocr.py). Chạy nguyên bộ PaddleOCR CPU của ứng dụng, không tự sửa dấu. Cả sáu vùng đều có chữ trả về. [Kết quả](OCR_UI.json) gồm 12 thao tác sửa trên 82 ký tự (CER 14,63%) và 12 thao tác sửa trên 20 từ (WER 60%). Các tiêu đề cùng font và nền, tập quá nhỏ để suy ra chất lượng nhận dạng tin nhắn.

**Ảnh SMS thực tế chưa chạy.** Cần ảnh có quyền nghiên cứu và bản chép tay. Từ thư mục gốc, dùng môi trường [PaddleOCR cục bộ](URL_OCR.md) chạy `python backend/evaluate_ocr.py` cho các tiêu đề. Thêm `--approved-sms` để chấm tập riêng thay cho tiêu đề.

1. Che định danh thủ công, cắt sát SMS, bỏ metadata, lưu trong `data/private/ocr/`. Dùng mã tệp ngẫu nhiên, chỉ chữ ASCII, số, gạch nối hoặc gạch dưới, phần mở rộng `.png`, `.jpg` hoặc `.jpeg`. Không đưa ảnh và bản chép tay vào Git.
2. Tạo `approved.csv` UTF-8 trong cùng thư mục với header `file,reference,research,privacy_review,permission_ref`. Nhập nội dung chép tay vào reference trước khi xem kết quả OCR. Hai cột phê duyệt cần giá trị `yes` và `approved`. Cột cuối là mã tham chiếu đến hồ sơ cấp phép giữ riêng. Không tự điền nếu chưa có quyền.
3. Công cụ tính khoảng cách Levenshtein sau chuẩn hóa NFC và khoảng trắng. CER tính cả dấu cách, WER tách từ theo khoảng trắng. Chia tổng số thao tác sửa cho tổng độ dài tham chiếu. Ảnh hợp lệ nhưng không đọc được tính như dự đoán rỗng. Ảnh hỏng, ảnh trùng hoặc thiếu mô hình làm dừng phép đo. Kết quả chỉ có số liệu tổng hợp.
