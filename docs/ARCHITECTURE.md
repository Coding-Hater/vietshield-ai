# Kiến trúc VietShield AI

Với hai sinh viên và 16 tuần, một backend FastAPI chia theo mô-đun giúp triển khai và kiểm thử qua một đầu mối. React dùng cùng origin với API. PostgreSQL chịu trách nhiệm lưu dữ liệu có cấu trúc. Huấn luyện và đánh giá offline trên Colab tách khỏi ứng dụng web.

## Luồng đang có

```mermaid
flowchart LR
    A["Trình duyệt"] --> B["nginx hoặc Vite dev proxy"]
    B --> C["FastAPI /api/v1"]
    C -->|SELECT 1| D["PostgreSQL"]
    C --> E["Baseline SMS trong bộ nhớ"]
```

| API | Phản hồi |
| --- | --- |
| `GET /api/v1/health` | HTTP 200, `status: ok`, độc lập với DB |
| `GET /api/v1/ready` | HTTP 200, `status: ready`, `database: connected` khi truy vấn thành công |
| `GET /api/v1/ready` khi chưa sẵn sàng | HTTP 503, `status: not_ready`, `database: unavailable` hoặc `not_configured` |
| `GET /docs` | Swagger UI |
| `POST /api/v1/messages/analyze` | Suy luận SMS tiếng Việt, điểm nhãn gộp rác/lừa đảo, mức rủi ro, giải thích và khuyến nghị |

Compose giới hạn cổng công bố ở loopback. nginx phục vụ React và chuyển tiếp API. FastAPI dùng một engine SQLAlchemy mỗi tiến trình, dọn pool khi tắt, và trả về trạng thái tổng quát khi truy vấn lỗi. Alembic đã có cấu hình PostgreSQL. Migration đầu tiên sẽ tạo cùng tính năng có nhu cầu lưu trữ.

## Luồng MVP văn bản

1. API xác thực độ dài, chuẩn hóa Unicode và che định danh theo cùng quy tắc với dữ liệu huấn luyện.
2. FastAPI nạp một lần mô hình có phiên bản sau khi kiểm tra SHA-256. Trả HTTP 503 nếu chưa nạp được mô hình.
3. Bộ suy luận chạy trên CPU và trả nhãn gộp, điểm mô hình và đóng góp của đặc trưng. Ánh xạ mức rủi ro bằng ngưỡng chọn trên validation.
4. API trả hướng dẫn phòng tránh theo mức cảnh báo. Luồng phân tích chạy độc lập với PostgreSQL và xử lý nội dung trong bộ nhớ. Tính năng lịch sử bổ sung sau khi chốt quyền lưu và xóa.

[Chi tiết ngưỡng, cách giải thích và contract API](MVP.md).

Dữ liệu dự kiến gồm `analysis_runs` với loại đầu vào, nhãn, mức rủi ro, thời điểm và phiên bản mô hình. Bảng `model_versions` lưu mã phiên bản, dấu vân tay dữ liệu/artifact, cấu hình thực nghiệm và chỉ số đã đo. Chỉ triển khai bảng, quan hệ và migration khi có luồng nghiệp vụ sử dụng.

## Phương pháp nghiên cứu

| Thành phần | Cách giải thích khi bảo vệ |
| --- | --- |
| TF-IDF và Logistic Regression | TF-IDF biểu diễn nội dung bằng trọng số của cụm từ hoặc chuỗi ký tự. Logistic Regression kết hợp có trọng số các đặc trưng để ước lượng điểm lừa đảo. Tích của giá trị đặc trưng và hệ số cho biết đóng góp vào log-odds của từng đặc trưng. |
| PhoBERT, PyTorch, Hugging Face | PhoBERT biểu diễn từ theo ngữ cảnh tiếng Việt. Tinh chỉnh lớp phân loại theo dữ liệu đã gán nhãn và dùng quy trình tách từ tương thích với checkpoint. So sánh với baseline trên cùng tập test. |
| XGBoost cho URL | Cây tăng cường có thể kết hợp các đặc trưng tính trực tiếp từ chuỗi như độ dài hostname và số nhãn tên miền. Giai đoạn thử nghiệm chỉ phân tích tĩnh. |
| PaddleOCR | Trích văn bản từ ảnh rồi dùng cùng luồng phân tích văn bản. Đo lỗi OCR riêng và sai khác kết quả ở bước phân loại sau OCR. |
| SHAP | Ước lượng đóng góp của đặc trưng đối với đầu ra mô hình. Trình bày giải thích theo đặc trưng và giới hạn khi các đặc trưng tương quan. |

[Quy trình dữ liệu cục bộ](DATASET.md) chốt nhóm và bản chia trước khi huấn luyện. Notebook đọc CSV và manifest của cùng phiên bản. Chọn mô hình và ngưỡng trên validation. Báo cáo precision, recall, F1 theo lớp, macro F1, confusion matrix và số mẫu từng lớp. Ghi nguồn, quyền sử dụng, hash bộ dữ liệu, seed, phiên bản thư viện và thiết lập chạy. Chỉ nạp artifact từ quy trình huấn luyện của nhóm đã xác minh nguồn.

## Bảo vệ dữ liệu và phân tích URL

- URL là dữ liệu đầu vào. Luồng phân tích tuyệt đối không truy vấn DNS, gửi HTTP, theo chuyển hướng hay tạo liên kết bấm được từ URL nghi ngờ.
- Ảnh dùng cho OCR có giới hạn kích thước, kiểu tệp và số pixel. Xử lý rồi xóa tệp tạm.
- Thiết kế lịch sử cần quyền truy cập, thời hạn lưu, xóa theo yêu cầu và hạn chế tối đa lưu nội dung gốc. Dữ liệu nhạy cảm không xuất hiện trong log hoặc artifact công khai.
- Mức rủi ro thể hiện tín hiệu của hệ thống. Hướng dẫn người dùng xác minh qua kênh chính thức trước khi làm theo yêu cầu trong tin nhắn.
