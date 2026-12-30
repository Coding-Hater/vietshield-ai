# TF-IDF v4 song ngữ Việt – Anh

**Thử nghiệm ngoại tuyến trên validation.** Đợt SMS cá nhân đã đóng khi chưa nhận tin nào. Nguồn bổ sung là [SMS Spam Collection, Tiago Almeida và José María Gómez Hidalgo, UCI, 2011](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), [DOI 10.24432/C5CC84](https://doi.org/10.24432/C5CC84), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). UCI mô tả nhiều nguồn gồm phản ánh tại Grumbletext, SMS tình nguyện tại NUS, luận án của Caroline Tagg và SMS Spam Corpus. Dữ liệu đã cũ, thiên về hội thoại của sinh viên Singapore và các tin spam được báo cáo. Chưa đo hiệu quả với lừa đảo tiếng Anh hiện nay, tin pha hai ngôn ngữ hoặc ngôn ngữ khác.

[Giao thức đã lưu trước khi chạy](BILINGUAL_PROTOCOL.md) ở commit `27a2a41` · [Chỉ số và mã băm](BILINGUAL.json) · [Mã thực nghiệm](../dataset_pipeline/bilingual.py)

## Dữ liệu và cách đo

Đọc 5.574 dòng trong tệp UCI đã xác minh SHA-256. Giữ nghĩa ham/spam, quy về mã nội bộ legitimate/scam để dùng bộ đo nhị phân. Mã scam ở đây bao gồm cả quảng cáo. Không coi đó là kết luận gian lận. Che định danh bằng quy tắc v2. Không mở liên kết trong tin. Không công bố bản chép hoặc trọng số.

Loại 55 dòng thiếu tín hiệu hoặc không qua kiểm tra sau che, 37 dòng thuộc nhóm chạm nguồn cũ và 649 bản dư trong nhóm. Đối chiếu 9.295 bản ghi như [quy trình lọc nguồn](FIELD_SMS.md), kể cả mẫu cũ từng loại. Chỉ dùng nội dung tham chiếu để chặn trùng. Không lấy nhãn test làm đặc trưng hay chọn cấu hình. Mẫu bỏ dấu và Jaccard có thể gộp nhầm hoặc bỏ qua diễn đạt khác. Với 4.833 đại diện còn lại, dùng StratifiedGroupKFold, seed 42, chia 2.899 train, 967 validation và 967 test giữ riêng. Bản chia Việt và mô hình đối chứng v3 được đối chiếu mã băm.

V3 dùng 3.491 tin train Việt. Ba ứng viên thêm 2.899 tin train Anh. Mô hình chung học một từ điển từ train, không có bộ định tuyến ngôn ngữ. TF-IDF ký tự 3–5 gram nhận diện mẫu ngắn và biến thể chính tả. Bổ sung TF-IDF từ đơn và cặp từ để xét ngữ cảnh liền kề. Mỗi khối chuẩn hóa L2 riêng trước khi ghép, vì vậy thay đổi cũng ảnh hưởng tỷ lệ đặc trưng. Giữ trọng số lớp cân bằng. Logistic Regression dùng C=10, LinearSVC dùng C=1, quyết định theo mặc định của từng bộ phân loại.

## Macro-F1 trên validation

| Cấu hình | Việt gốc, 452 | Việt ham/spam, 712 | Anh UCI, 967 |
|---|---:|---:|---:|
| v3 chỉ học tiếng Việt | 93,72% | 87,98% | 87,12% |
| Thêm train Anh, ký tự | 94,22% | 88,16% | 94,92% |
| **v4 ký tự + từ, Logistic Regression** | **94,04%** | **88,68%** | **94,73%** |
| Ký tự + từ, LinearSVC | 92,19% | 88,17% | 95,03% |

Chọn `word_lr` theo trung bình đều ba nguồn sau khi kiểm tra mức giảm tối đa trên từng nguồn Việt. Phần lớn mức tăng tiếng Anh đã xuất hiện khi chỉ bổ sung dữ liệu. Thêm đặc trưng từ giúp nguồn Việt ham/spam, giảm nhẹ điểm hai nguồn còn lại so với mô hình ký tự song ngữ.

### Lỗi còn lại

| Validation | Báo nhầm v3 → v4 | Bỏ sót v3 → v4 |
|---|---:|---:|
| Việt gốc | 17 → 19 | 7 → 4 |
| Việt ham/spam | 7 → 5 | 21 → 21 |
| Anh UCI | 23 → 6 | 18 → 10 |

- Việt gốc có 18/19 cảnh báo nhầm v4 trên tin dài hơn 60 ký tự sau che. Cả hai cảnh báo nhầm tăng thêm theo số đếm nằm trong nhóm dài.
- Việt ham/spam còn 14/21 ca bỏ sót ở nhóm tối đa 60 ký tự. Số bỏ sót không giảm dù Macro-F1 tăng. Cải thiện đến từ giảm hai báo nhầm trên tin ngắn.
- Với UCI, báo nhầm trên tin ngắn giảm từ 14 xuống 4. Cả 10 tin spam còn bỏ sót đều dài hơn 60 ký tự. Không có vector rỗng trên ba validation. Phân nhóm độ dài mang tính mô tả, chưa chứng minh nguyên nhân và không dùng để đặt ngưỡng.

Không chấm test, không thay phiên bản phục vụ. Cả ba validation đã tham gia chọn mô hình. Chênh lệch nhỏ ở tiếng Việt chưa chứng minh cải thiện tổng quát hóa.

## Chạy lại tại máy nghiên cứu

Cần môi trường Python 3.11 với scikit-learn 1.9.1, bản chia v3 và các [nguồn đối chiếu riêng](FIELD_SMS.md). Chạy trong thư mục gốc với thư mục đầu ra mới. Không thay đổi khóa hay ghi đè kết quả đã có.

```powershell
if (!(Test-Path data/external/uci228.zip)) {
    Invoke-WebRequest 'https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip' -OutFile data/external/uci228.zip
}
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
& 'artifacts/.phobert-env/Scripts/python.exe' -m dataset_pipeline.bilingual
```

Đầu ra riêng tại `artifacts/bilingual-v4/` gồm `model.joblib` và `validation.json`. Chỉ dùng mô hình tin cậy tại máy. Trên bản clone công khai, `python -m pytest -q dataset_pipeline/tests` kiểm tra đối chiếu ma trận, mã băm v3 và quy tắc chọn. Không cần tải SMS để chạy kiểm thử.

Đã kiểm tra SHA-256 của mô hình cục bộ trước khi nạp lại, dựng lại bản chia UCI và tính lại ba validation. Các ma trận, chỉ số và số lỗi theo độ dài đều khớp báo cáo. Bộ kiểm thử dữ liệu đạt 121/121.
