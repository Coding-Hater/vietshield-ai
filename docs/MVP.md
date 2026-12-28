# MVP phân tích tin nhắn

Mở giao diện VietShield AI, nhập SMS tiếng Việt và chọn **Phân tích**. Giao diện hiển thị mức rủi ro, nhãn dự đoán, điểm của lớp gộp **rác hoặc lừa đảo**, các cụm ký tự ảnh hưởng đến điểm và khuyến nghị. [Cách chạy dự án](../README.md).

## API và artifact

Gửi `POST /api/v1/messages/analyze` với JSON chứa trường `text` từ 1 đến 2.000 ký tự. API xử lý cục bộ bằng cùng quy tắc chuẩn hóa và che định danh đã dùng cho tập dữ liệu huấn luyện. Nội dung không được ghi vào lịch sử, cache phản hồi hoặc log. Đường dẫn xuất hiện trong tin nhắn được xử lý như văn bản. Phân tích văn bản chạy được khi chưa kết nối PostgreSQL.

| Phản hồi | Nội dung |
| --- | --- |
| HTTP 200 | `label`, `label_text`, `positive_class`, `score`, `risk`, `model_version`, `contributions` và `recommendations`. |
| HTTP 422 | Văn bản rỗng, vượt giới hạn, còn tín hiệu định danh hoặc thiếu đặc trưng có thể dùng sau khi che. |
| HTTP 503 | Artifact thiếu, sai fingerprint hoặc không tương thích với môi trường suy luận. |

FastAPI chỉ giải tuần tự artifact `vs-public-sms-v1-baseline` đã khớp SHA-256 `96759b002e71a3f70a0586b3315209a40d0ee99528d87a93e01e5b9f705507c9`. Các phiên bản thư viện suy luận được ghim trong backend. Giữ file Joblib ngoài Git và chỉ dùng artifact đáng tin cậy có mã phiên bản xác minh. [Báo cáo huấn luyện](BASELINE_REPORT.md).

## Nhãn và mức rủi ro

Baseline phân loại hai nhãn `legitimate` và `scam`. `scam` là mã kỹ thuật của lớp gộp **rác hoặc lừa đảo**. Điểm từ 0 đến 1 là đầu ra mô hình cho lớp gộp. Điểm chưa qua hiệu chỉnh xác suất và không thể hiện xác suất lừa đảo riêng. Nhãn dự đoán giữ quy tắc phân loại của baseline với mốc 0,50. Ba mức sau phục vụ khuyến nghị xác minh.

| Mức | Điểm lớp gộp | Số mẫu validation | Nhãn dương trong mức |
| --- | --- | ---: | ---: |
| Thấp | Dưới 0,40 | 312 | 6 |
| Trung bình | Từ 0,40 đến dưới 0,64 | 25 | 15 |
| Cao | Từ 0,64 | 115 | 111 |

Hai ngưỡng được chọn trên **452 mẫu validation**, dùng lưới bước 0,01. Chọn mốc thấp lớn nhất không vượt 0,50 mà tỷ lệ bắt được lớp dương từ mốc đó đạt ít nhất 95%. Mốc 0,40 đạt recall 95,45%. Chọn mốc cao nhỏ nhất từ 0,50 có ít nhất 20 tin vượt ngưỡng và precision từ 95%. Mốc 0,64 đạt precision 96,52%. Tập test được giữ nguyên cho kết quả baseline đã báo cáo. Các mốc này cần đánh giá lại khi có nguồn SMS hoặc chiến dịch khác.

### Mở rộng tuần 15–16

API trả thêm `risk_policy` và `thresholds` theo phiên bản thực sự suy luận. Baseline dùng `baseline-v1`. PhoBERT dùng `phobert-v1` với ngưỡng 0,0089 và 0,69 chọn trên cùng validation. Lưới 0,01 ban đầu cho ngưỡng thấp bằng 0 nên quy trình tinh chỉnh khoảng đầu với bước 0,0001. Có 305, 23 và 124 mẫu lần lượt ở mức thấp, trung bình và cao, trong đó 6, 8 và 118 mẫu mang nhãn dương. Đây là kết quả thăm dò, chưa kiểm chứng trên nguồn độc lập. [Chi tiết và khoảng bất định](THESIS.md).

## Giải thích

Mỗi n-gram ký tự có đóng góp bằng giá trị TF-IDF nhân hệ số của Logistic Regression. Tổng đóng góp trên mọi đặc trưng cộng hệ số chặn là log-odds của lớp gộp. Giá trị dương làm tăng điểm lớp gộp và giá trị âm làm giảm điểm. API trả tối đa ba cụm cho mỗi chiều để giao diện dễ đọc. Các cụm ký tự có thể chồng lấp và là dấu hiệu của mô hình. Nên xác minh tin nhắn qua kênh chính thức trước khi chuyển tiền hoặc cung cấp thông tin.
