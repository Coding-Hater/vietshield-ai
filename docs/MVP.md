# MVP phân tích tin nhắn

Mở VietShield AI, nhập SMS tiếng Việt và chọn **Phân tích**. Xem mức cảnh báo và khuyến nghị trước. Mở **Điểm mô hình và cách xác định mức cảnh báo** để xem nhãn kỹ thuật và điểm của lớp gộp **rác hoặc lừa đảo**. [Cách chạy dự án](../README.md).

## API và artifact

Gửi `POST /api/v1/messages/analyze` với JSON chứa trường `text` từ 1 đến 2.000 ký tự. API xử lý cục bộ bằng cùng quy tắc chuẩn hóa và che định danh đã dùng cho tập dữ liệu huấn luyện. Nội dung không được ghi vào lịch sử, cache phản hồi hoặc log. Đường dẫn xuất hiện trong tin nhắn được xử lý như văn bản. Phân tích văn bản chạy được khi chưa kết nối PostgreSQL.

| Phản hồi | Nội dung |
| --- | --- |
| HTTP 200 | `label`, `label_text`, `positive_class`, `score`, `risk`, `model_version`, `contributions` và `recommendations`. |
| HTTP 422 | Văn bản rỗng, vượt giới hạn, còn tín hiệu định danh hoặc thiếu đặc trưng có thể dùng sau khi che. |
| HTTP 503 | Artifact thiếu, sai fingerprint hoặc không tương thích với môi trường suy luận. |

FastAPI kiểm tra SHA-256 trước khi nạp từng bộ trọng số. Dùng đúng quy tắc che của phiên bản đã chọn. Xem [danh mục và cách đổi phiên bản](WORKSPACE.md), [báo cáo baseline v1](BASELINE_REPORT.md) và [đối chiếu v2](SMS_V2.md).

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

### Vì sao tin có điểm dưới 0,50 vẫn cần xác minh?

Điểm lớn hơn 0,50 cho nhãn kỹ thuật `scam`. Ngưỡng cảnh báo phục vụ quyết định khác. Mục tiêu là giữ recall validation ít nhất 95% khi tính cả cảnh báo trung bình. Trên 452 tin validation có 132 tin dương, cùng quy tắc chọn ngưỡng cho kết quả dưới đây. Các số trong cột giữa lần lượt là tổng số tin và số tin dương theo nhãn nguồn.

| Phiên bản | Mốc thấp / cao | Mức trung bình | Trong đó điểm ≤ 0,50 | Recall khi cảnh báo từ mức trung bình | Recall nếu chỉ cảnh báo khi điểm > 0,50 |
|---|---|---|---|---:|---:|
| Baseline v1 và v2 | 0,40 / 0,64 | 25 / 15 | 11 / 6 | 126/132 = 95,45% | 120/132 = 90,91% |
| PhoBERT v1 | 0,0089 / 0,69 | 23 / 8 | 20 / 7 | 126/132 = 95,45% | 119/132 = 90,15% |
| PhoBERT v2 | 0,01 / 0,83 | 22 / 5 | 18 / 4 | 126/132 = 95,45% | 122/132 = 92,42% |

Với PhoBERT v1, đồng nhất cảnh báo với nhãn sẽ giảm 13 cảnh báo nhầm nhưng bỏ qua thêm 7 tin dương. Với v2, đánh đổi tương ứng là 14 và 4. Giữ hai quyết định riêng, dùng **Cần xác minh thêm** cho toàn bộ vùng trung bình trên kết quả và lịch sử. Nhãn kỹ thuật nằm trong phần chi tiết có giải thích. API vẫn trả cả hai để đối chiếu. Mốc 0,0089 chỉ mô tả phân bố điểm v1 trên validation, không tương ứng với xác suất lừa đảo 0,89%.

Đối chiếu [v1](RECHECK.json) và [v2](RECHECK_V2.json) bằng trường `middle_predicted_legitimate`. Đây là đánh đổi đo tại nguồn hiện tại. Không có cam kết recall 95% khi triển khai trên nguồn mới.

## Giải thích

Mỗi n-gram ký tự có đóng góp bằng giá trị TF-IDF nhân hệ số của Logistic Regression. Tổng đóng góp trên mọi đặc trưng cộng hệ số chặn là log-odds của lớp gộp. Giá trị dương làm tăng điểm lớp gộp và giá trị âm làm giảm điểm. API trả tối đa ba cụm cho mỗi chiều để giao diện dễ đọc. Các cụm ký tự có thể chồng lấp và là dấu hiệu của mô hình. Nên xác minh tin nhắn qua kênh chính thức trước khi chuyển tiền hoặc cung cấp thông tin.
