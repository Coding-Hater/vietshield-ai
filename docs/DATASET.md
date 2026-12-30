# Quy trình dữ liệu tin nhắn tiếng Việt

**SMS do người nhận tự nguyện đóng góp** đi qua [quy trình đánh giá riêng](FIELD_SMS.md) và [phiếu thông tin](SMS_PARTICIPANT.md). Không đưa các tin này vào `intake.csv` hoặc lệnh `build` bên dưới. Quy trình CSV này dành cho nguồn có quyền tạo bản chia huấn luyện.

Giai đoạn tuần 3–4 chuẩn bị tập dữ liệu nhị phân có nguồn gốc và bản chia cố định. Hai sinh viên gán nhãn độc lập, sau đó cùng giải quyết trường hợp cần xem xét. Công cụ chạy cục bộ và chỉ đọc các CSV do nhóm cung cấp.

## Nguồn công khai có sẵn

Nhóm tác giả công bố 2.991 SMS tiếng Việt thu thập thực tế và gán nhãn theo giấy phép CC BY 4.0. Bản `a90e2bd` đã được tải vào `data/external/vietnamese-sms-a90e2bd/`, ngoài Git. Kiểm tra cục bộ đếm được 2.193 mẫu nhãn `0` (hợp lệ) và 798 mẫu nhãn `1` (rác hoặc lừa đảo). Ghi nguồn khi sử dụng và giữ nguyên nghĩa nhãn khi báo cáo baseline. [Thẻ dữ liệu](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset), [tệp ở phiên bản đã tải](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset/tree/a90e2bd).

`train.csv` có 2.394 dòng và `test.csv` có 597 dòng. Kiểm tra bằng khóa Unicode, chữ hoa thường và khoảng trắng của công cụ phát hiện 28 nội dung chuẩn hóa xuất hiện ở cả hai tập gốc. Một số mẫu cũng còn chuỗi giống mã OTP. Baseline cục bộ dùng `full_dataset.csv`, rà định danh theo quy tắc, kiểm tra xung đột nhãn và chia nhóm mới. Xem quy trình tái lập, số mẫu bị loại và kết quả thực tế trong [báo cáo baseline](BASELINE_REPORT.md).

## 1. Thu thập và lưu nguồn

- Chọn tin nhắn tiếng Việt đã xuất hiện thực tế. Ưu tiên nguồn cảnh báo có nội dung gốc hoặc tin nhắn do người tham gia tự nguyện cung cấp. Xác minh nguồn, quyền nghiên cứu, điều kiện lưu giữ và quyền đưa dữ liệu đã ẩn danh lên Colab trước khi nhập. Chỉ thu nội dung cần thiết cho bài toán.
- Thu thập cả tin lừa đảo đã có bằng chứng và tin hợp lệ có ngữ cảnh xác nhận, từ nhiều kênh, thời điểm và loại giao dịch. Ghi phương pháp lấy mẫu để phân tích thiên lệch. Giữ nguyên dấu tiếng Việt và cách viết trong tin nhắn.
- Lưu hồ sơ chứng minh nguồn và quyền sử dụng ở kho riêng có phân quyền. Dùng mã nguồn và mã mẫu tự sinh, tránh dùng số điện thoại, ID tài khoản hoặc tên người gửi làm định danh.
- Ghi lại thời điểm thu thập và bằng chứng gán nhãn dưới mã mẫu trong kho riêng nếu cần phân xử. Loại ảnh chụp và metadata không cần thiết. Không mở URL, truy vấn DNS, theo chuyển hướng hay truy cập tên miền được nhắc trong tin nhắn.
- Xử lý dữ liệu thô cục bộ, giới hạn người truy cập, thống nhất hạn giữ và xóa dữ liệu theo thỏa thuận của nguồn. Tránh tải dữ liệu lên GitHub, Colab hoặc công cụ chia sẻ trước khi rà soát riêng tư và kiểm tra quyền.

Từ thư mục gốc, tạo `data/private/`. Dùng CSV UTF-8, mỗi tin nhắn một bản ghi, có header dưới đây. Bao nội dung chứa dấu phẩy, xuống dòng hoặc dấu ngoặc kép theo quy tắc CSV; dùng trình soạn văn bản khi kiểm tra nội dung thô. Thư mục `data/` đã nằm trong `.gitignore`.

| Tệp | Header | Giải thích |
| --- | --- | --- |
| `source_register.csv` | `source_id,reference,permission_reference,research,colab` | `reference` là mã hoặc vị trí hồ sơ nguồn. `permission_reference` trỏ đến bằng chứng về phạm vi được dùng. `research` và `colab` nhận `yes` hoặc `no`. |
| `intake.csv` | `message_id,source_id,collected_on,text,campaign_id,template_id` | Mỗi `message_id` duy nhất. `collected_on` dùng YYYY-MM-DD. Hai mã nhóm có thể để trống nếu chưa có căn cứ. |

Các mã chỉ dùng chữ ASCII, số, dấu gạch dưới hoặc gạch ngang, bắt đầu bằng chữ hoặc số và tối đa 64 ký tự. Dùng chung hệ mã chiến dịch và mẫu giữa các nguồn. Công cụ từ chối mẫu thuộc nguồn thiếu hồ sơ hoặc chưa cho phép nghiên cứu.

## 2. Ẩn danh và rà soát nhóm

```powershell
python -m pip install -r dataset_pipeline/requirements.txt
python -m dataset_pipeline sanitize
```

Công cụ chuẩn hóa Unicode NFC và khoảng trắng, sau đó che dấu hiệu email, đường dẫn hoặc tên miền rõ ràng, IPv4, số điện thoại, mã xác thực, dãy số dài và tài khoản có dấu @. Mọi xử lý diễn ra trên chuỗi tại máy. `review_queue.csv` vẫn có thể chứa thông tin nhận dạng mà quy tắc chưa nhận ra.

1. Sao chép `review_queue.csv` thành `reviewed.csv`. Rà từng bản ghi. Che họ tên, địa chỉ, tên tài khoản, mã giao dịch, chuỗi che giấu thông tin và mọi ngữ cảnh có thể nhận diện người. Có thể dùng `[TEN]`, `[DIA_CHI]`, `[TAI_KHOAN]` và `[MA_GIAO_DICH]`. Giữ các từ chỉ hành vi cần phân loại.
2. Đánh `privacy_review=approved` khi đã duyệt; dùng `exclude` và ghi `review_note` nếu cần loại. Ghi lý do bằng mã hoặc mô tả ngắn không chứa dữ liệu riêng tư. Giữ nguyên `intake_fingerprint` do công cụ sinh.
3. Rà các biến thể gần trùng, kể cả giữa các nguồn. Gán cùng `campaign_id` khi có căn cứ về cùng chiến dịch. Gán cùng `template_id` cho tin dùng chung khung câu hoặc chỉ khác tên, số, URL, số tiền, dấu câu hay cách viết. Điền mã còn trống khi có căn cứ. Nếu phải sửa mã đã khai, cập nhật intake rồi tạo và rà soát lại danh sách.
4. Khi nội dung đã duyệt thay đổi, yêu cầu gán nhãn lại độc lập trên nội dung mới. Giữ bản đầu vào, bản rà soát, hai lượt gán nhãn và quyết định phân xử trong hồ sơ riêng tư của từng phiên bản.

Kết nối nhóm có tính bắc cầu. Nếu hai mẫu có cùng chiến dịch và một mẫu trong số đó trùng mẫu với tin ở nguồn khác, cả ba thuộc một nhóm. Công cụ tự nối các mẫu trùng văn bản chuẩn hóa ở đầu vào và sau ẩn danh. Bước phát hiện gần trùng dựa trên rà soát thủ công.

## 3. Gán nhãn độc lập và phân xử

Chỉ cung cấp `message_id` và văn bản đã duyệt cho hai lượt đánh giá. Giữ riêng kết quả của mỗi người tới khi cả hai hoàn tất. Có thể tham khảo bằng chứng đã xác minh trong kho riêng khi phân xử.

| Nhãn | Tiêu chí |
| --- | --- |
| `scam` | Có bằng chứng tin nhắn là lừa đảo hoặc giả mạo để yêu cầu chuyển tiền, cung cấp thông tin, OTP, thông tin đăng nhập hay thực hiện hành vi gây thiệt hại. |
| `legitimate` | Có căn cứ xác nhận đây là giao tiếp hoặc thông báo hợp lệ trong ngữ cảnh thực. |
| `uncertain` | Nội dung thiếu ngữ cảnh, nguồn không đủ xác minh hoặc bằng chứng mâu thuẫn. Dùng nhãn này khi dấu hiệu như URL, giục gấp hoặc lỗi chính tả đứng riêng lẻ. |

- `labels_a.csv` và `labels_b.csv` có header `message_id,label` và đúng một dòng cho mỗi mẫu `approved`.
- Sau khi đối chiếu, ghi `adjudication.csv` với header `message_id,label,reason` cho mọi mẫu bất đồng hoặc có ít nhất một nhãn `uncertain`. Hai sinh viên ghi căn cứ cho quyết định `legitimate`, `scam` hoặc `exclude`. Chọn `exclude` nếu chưa đủ căn cứ sau phân xử. Nếu không có mẫu cần phân xử, có thể bỏ tệp hoặc chỉ giữ header.
- Manifest đếm số cặp nhãn độc lập và số cặp khớp trước phân xử, kể cả khi cùng là `uncertain`. Đây là thống kê quy trình gán nhãn.

## 4. Chốt phiên bản và chia tập

```powershell
python -m dataset_pipeline build --reference vs-text-v1
```

Chọn mã phiên bản riêng cho mỗi lần phát hành. Công cụ kiểm tra nguồn và danh sách mẫu đã duyệt, giải quyết nhãn, gom nhóm liên thông và loại bản trùng. Khi cùng nội dung chuẩn hóa sau ẩn danh mà vẫn khác nhãn, dừng và yêu cầu rà lại thay vì tự chọn nhãn. Nếu bản trùng trùng nhãn, giữ một bản theo thứ tự mã mẫu.

`StratifiedGroupKFold` tạo năm fold, cố gắng cân bằng nhãn và giữ nguyên nhóm. Fold 0 là test, fold 1 là validation và ba fold còn lại là train. Seed 42 được ghi vào manifest. Tỷ lệ mục tiêu là 60/20/20, số lượng thực tế phụ thuộc kích thước nhóm. Nếu mỗi nhãn chưa có ít nhất năm nhóm hoặc một tập thiếu lớp, cần xem lại quy mô và phân bố dữ liệu. Giữ nguyên test khi so sánh các mô hình trên cùng phiên bản.

Đầu ra trong `data/releases/<reference>/` gồm hai tệp:

- `dataset.csv` chứa `text,label,group_id,split`. Chỉ tải bản phát hành đã duyệt lên môi trường huấn luyện được phép.
- `manifest.json` chứa mã phiên bản, SHA-256, seed, phiên bản thư viện, bảng phân bố nhãn và nhóm, số mẫu phải loại và quyền Colab tổng hợp từ các nguồn đóng góp. Một nguồn thiếu quyền Colab khiến cả phiên bản chỉ dùng trong môi trường cục bộ được phép.

Notebook [baseline](../notebooks/01_text_baseline.ipynb) đọc manifest trước khi yêu cầu CSV. Notebook đối chiếu fingerprint, số dòng, các tập và tính tách biệt theo nhóm, sau đó dùng đúng bản chia đã chốt. Rà soát lại quyền và nội dung trước khi tải dữ liệu lên dịch vụ bên ngoài.

## 5. Kiểm tra và nghiệm thu

```powershell
python -m pip install -r dataset_pipeline/requirements-dev.txt
python -m pytest -q dataset_pipeline/tests
```

Bộ kiểm thử dùng metadata, cấu trúc CSV và các token kỹ thuật tách rời. Baseline công khai đã chạy cục bộ trên bản chia cố định với nhãn gộp của nguồn. Quy trình cho dữ liệu do nhóm gán nhãn yêu cầu hồ sơ quyền sử dụng, hai lượt nhãn độc lập, bản duyệt ẩn danh, manifest có phân bố thật và tập test đã cố định. Lưu các đầu vào riêng tư và bản phát hành theo cùng mã phiên bản để tái lập.
