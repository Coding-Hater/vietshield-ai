# Báo cáo baseline SMS tiếng Việt

Đã chạy baseline TF-IDF ký tự và Logistic Regression cục bộ trên bản dữ liệu `vs-public-sms-v1`. Trên tập test đã khóa gồm 454 tin nhắn, mô hình đạt **accuracy 94,93%** và **macro F1 93,90%**. Lớp dương là nhãn gộp rác hoặc lừa đảo của bộ dữ liệu nguồn.

## Nguồn, ẩn danh và kiểm tra nhãn

Dùng `full_dataset.csv` ở bản Hugging Face `a90e2bd`, gồm 2.991 SMS tiếng Việt. Tệp cục bộ có đúng SHA-256 `8a29d50a6335c8938b8beef0a3daf57d276e880244394da453bc656f5a4c7847`. Tác giả gồm Tran Nguyen Thai Tuan, Le Hoang Khang, Nguyen Minh Tai, Nguyen Van Thang và Mai Hoang Dinh. Giấy phép do nguồn công bố là CC BY 4.0. [Thẻ bộ dữ liệu](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset), [phiên bản nguồn](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset/tree/a90e2bd).

Mã xử lý che URL kể cả dạng làm lệch cú pháp, email, số điện thoại, dãy số, mã có chữ và số trong trường xác thực, và các mẫu tên hoặc địa chỉ nhận diện bằng quy tắc. Có 2.557 dòng thay đổi sau khi che và chuẩn hóa Unicode, khoảng trắng. Một lượt dò độc lập theo mẫu chuỗi trên 2.991 dòng cho kết quả dưới đây. URL trong tin nhắn chỉ được xử lý như văn bản.

| Kiểm tra | Trước xử lý | Sau xử lý |
| --- | ---: | ---: |
| Chuỗi số 4–8 chữ số gần từ khóa OTP | 178 | 0 |
| Dấu hiệu URL có scheme HTTP/HTTPS hoặc dạng hxxp | 1.325 | 0 |
| Dòng chứa chữ số thập phân | 2.235 | 0 |

Các phép dò trên không bao phủ toàn bộ thông tin có thể nhận dạng qua ngữ cảnh. Bản dữ liệu, manifest và artifact mô hình nằm trong thư mục cục bộ ngoài Git. Lần chạy này dùng CPU cục bộ, chưa tải bản dữ liệu lên Colab.

Nhãn gốc có 2.193 tin hợp lệ và 798 tin rác/lừa đảo. Kiểm tra thấy một khóa văn bản chuẩn hóa mang hai nhãn trước ẩn danh và ba khóa sau ẩn danh. Quy trình loại toàn bộ sáu dòng có mâu thuẫn nhãn phát hiện được qua khóa trùng. Có bốn nhóm gần trùng chứa cả hai nhãn trong bản cuối. Mỗi nhóm vẫn nằm trọn trong một tập.

Phép dò từ khóa sau ẩn danh cũng cho thấy tín hiệu chồng lấn. Có dấu hiệu quảng cáo hoặc khuyến mại ở 569 tin nhãn hợp lệ và 26 tin nhãn gộp. Có cụm từ về chuyển tiền, nạp tiền hoặc thông tin xác thực ở 273 tin nhãn hợp lệ và 32 tin nhãn gộp. Đây là kiểm tra độ nhất quán bề mặt. Lần chạy giữ nhãn gốc ở các dòng được giữ lại và chưa có hai lượt gán nhãn độc lập xác minh riêng tin rác và ca lừa đảo.

| Lý do loại | Hợp lệ | Rác/lừa đảo | Tổng |
| --- | ---: | ---: | ---: |
| Trùng văn bản, giữ một bản | 584 | 112 | 696 |
| Thiếu văn bản sau khi che | 1 | 22 | 23 |
| Trùng văn bản với nhãn mâu thuẫn | 3 | 3 | 6 |
| Tín hiệu định danh còn sót hoặc phép che chưa ổn định | 1 | 2 | 3 |
| **Tổng** | **589** | **139** | **728** |

## Bản chia đã khóa

Gom liên thông theo văn bản gốc chuẩn hóa, văn bản đã ẩn danh, mẫu bỏ dấu câu và cặp gần trùng theo Jaccard trên tập trigram ký tự. Ngưỡng gần trùng là 0,85 cho mẫu dài tối thiểu 24 ký tự. Có 9.824 liên kết gần trùng trước bước loại mẫu. Chia với `StratifiedGroupKFold` năm fold và seed 42. Kiểm tra trên bản cuối cho thấy **0 cặp gần trùng theo quy tắc này nằm ở hai tập khác nhau** và **0 nhóm dùng chung giữa các tập**.

| Tập | Hợp lệ | Rác/lừa đảo | Tổng mẫu | Nhóm |
| --- | ---: | ---: | ---: | ---: |
| Train | 962 | 395 | 1.357 | 1.164 |
| Validation | 320 | 132 | 452 | 389 |
| Test | 322 | 132 | 454 | 389 |
| **Tổng** | **1.604** | **659** | **2.263** | **1.942** |

## Kết quả thực nghiệm

TF-IDF dùng n-gram ký tự độ dài 3–5, với tần suất dưới tuyến tính. Từ vựng và trọng số TF-IDF được học từ train. Các cấu hình Logistic Regression có `C` bằng 0,1, 1 và 10 đạt macro F1 validation lần lượt **41,45%**, **91,15%** và **94,34%**. Chọn `C=10`, giữ nguyên mô hình đã fit trên train và đánh giá trên test. Đối chứng dự đoán mọi tin là hợp lệ đạt accuracy **70,93%** và macro F1 **41,49%** trên cùng test.

| Nhãn trên test | Precision | Recall | F1 | Số mẫu |
| --- | ---: | ---: | ---: | ---: |
| Hợp lệ | 96,87% | 95,96% | 96,41% | 322 |
| Rác/lừa đảo | 90,37% | 92,42% | 91,39% | 132 |
| **Trung bình macro** | **93,62%** | **94,19%** | **93,90%** | **454** |

| Nhãn thật | Dự đoán hợp lệ | Dự đoán rác/lừa đảo |
| --- | ---: | ---: |
| Hợp lệ | 309 | 13 |
| Rác/lừa đảo | 10 | 122 |

Kết quả đo khả năng dự đoán nhãn gộp trên một bộ SMS. Cần tập nhãn có bằng chứng riêng về lừa đảo để đo khả năng phát hiện lừa đảo thuần túy. Gom nhóm theo tương đồng câu chữ giảm rò rỉ mẫu gần trùng quan sát được. Khả năng tổng quát sang chiến dịch hoặc nguồn hoàn toàn mới vẫn cần một đợt đánh giá riêng.

## Tái lập

Từ thư mục gốc, chạy các lệnh dưới đây với tên thư mục bản phát hành và artifact mới nếu các đường dẫn đã tồn tại.

```powershell
python -m pip install -r dataset_pipeline/requirements.txt
python -m dataset_pipeline.public_sms data/external/vietnamese-sms-a90e2bd/full_dataset.csv data/releases/vs-public-sms-v1
python -m dataset_pipeline.baseline data/releases/vs-public-sms-v1 artifacts/vs-public-sms-v1-baseline
```

- SHA-256 của `dataset.csv` là `385792fe9a344a597e8c19412586d495df99d4c01448b18cd50657f3f47a3f31`.
- Lần chạy dùng Python 3.11.9, scikit-learn 1.9.1 và Joblib 1.6.0.
- `data/releases/vs-public-sms-v1/manifest.json` lưu phân bố, quyết định loại dòng và thông tin nguồn. `artifacts/vs-public-sms-v1-baseline/baseline_metrics.json` lưu số đo đầy đủ. Mô hình nằm cạnh báo cáo JSON.
