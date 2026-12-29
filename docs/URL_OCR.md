# Tuần 11–12 · Đường dẫn và ảnh chụp

## Chạy cục bộ

Dùng Python 3.11 trong môi trường ảo backend. Từ thư mục gốc chạy các lệnh sau trước khi khởi động lại FastAPI.

```powershell
.\backend\.venv\Scripts\python -m pip install -r backend/requirements-dev.txt -r backend/requirements-ocr.txt
.\backend\.venv\Scripts\python backend/download_ocr.py
```

Chỉ bước chuẩn bị cần Internet. Script lấy ba tệp suy luận cho mỗi mô hình từ hai revision cố định của PaddlePaddle trên Hugging Face, kiểm tra SHA-256 của trọng số và ghi vào `artifacts/ocr/` ngoài Git. Các nguồn là [PP-OCRv5_mobile_det](https://huggingface.co/PaddlePaddle/PP-OCRv5_mobile_det/tree/0d63e78e2b680928f6b1747d76a08db6e645efb7) và [latin_PP-OCRv5_mobile_rec](https://huggingface.co/PaddlePaddle/latin_PP-OCRv5_mobile_rec/tree/ab2cd5cc5fa6309be2e5acdfe66eca2c2c127d57). Chỉ dùng thư mục mô hình tin cậy. Có thể đặt `VIETSHIELD_OCR_DIR` trỏ tới thư mục chứa cả hai mô hình.

Với Docker Compose, chạy script tải trên máy chủ bằng Python 3.11, đặt `INSTALL_OCR=true` trong `.env` rồi chạy `docker compose up --build`. Compose gắn thư mục mô hình ở chế độ chỉ đọc. Mặc định tắt cài Paddle để giữ bản build nhẹ. URL dùng được độc lập. Phân tích văn bản sau OCR cần [artifact baseline](MVP.md).

## Đường dẫn

React gửi JSON có trường `url` tới `POST /api/v1/urls/analyze`. Nhập URL HTTP(S) đầy đủ hoặc tên miền kèm đường dẫn tùy chọn (không có cổng hay thông tin đăng nhập khi thiếu giao thức), tối đa 4.096 ký tự. API tách chuỗi bằng urllib.parse, kiểm tra IP và chuẩn hóa tên miền bằng IDNA cục bộ. Từ chối định dạng sai bằng HTTP 422. API trả `risk`, `signals`, `recommendation` và `version`. Không gửi lại URL, tạo liên kết, tra DNS, truy vấn danh tiếng hay mở trang.

Bộ quy tắc `url-rules-v2` đếm mỗi dấu hiệu một lần.

- Có phần thông tin người dùng trước dấu @ trong địa chỉ máy chủ.
- Dùng HTTP hoặc dùng cổng khác mặc định. Mỗi điều kiện tính riêng.
- Dùng IP trực tiếp, tên miền quốc tế mã hóa Punycode hoặc tên miền có ít nhất năm nhãn. Mỗi điều kiện tính riêng.
- Tổng chiều dài vượt 200 ký tự.
- Dấu hiệu giả thương hiệu khi hostname sau chuẩn hóa và bỏ dấu chấm, gạch nối chứa `vietcombank` hoặc `vcbdigibank` bên ngoài `vietcombank.com.vn` và tên miền con đúng ranh giới nhãn. Căn cứ [FAQ chính thức VCB Digibank, phần đăng nhập web](https://digibankm5.vietcombank.com.vn/get_file/ibomni/html/faq_uiux/index.html?theme=theme-mass). Danh sách hiện chỉ bao phủ thương hiệu này. Miễn quy tắc này vẫn xét HTTP, thông tin trước @ và các tín hiệu khác.
- Host đúng bằng `bit.ly` hoặc `t.co` có thể che đích đến theo [tài liệu Bitly](https://dev.bitly.com/api-reference/) và [trợ giúp X](https://help.x.com/en/using-x/url-shortener). Không giải rút gọn.
- Đuôi `.top` và `.xyz` là tín hiệu yếu dựa trên quan sát lịch sử trong [Interisle, Phishing Landscape 2023](https://interisle.net/s/PhishingLandscape2023.pdf). Riêng đuôi miền chỉ nâng cảnh báo lên trung bình. Website hợp pháp vẫn có thể dùng các đuôi này.

Các danh sách trên nằm trong mã nguồn, không cập nhật qua mạng. Chỉ so tên máy chủ, bỏ dấu chấm cuối. Không suy diễn HTTPS khi thiếu giao thức. Bỏ qua từ khóa trong query và đường dẫn khi xét thương hiệu.

Không có dấu hiệu thì mức thấp. Một dấu hiệu thì mức trung bình. Mức cao khi có từ hai dấu hiệu, có thông tin trước @ hoặc có dấu hiệu giả thương hiệu. Đây là quy ước thủ công, chưa hiệu chỉnh bằng dữ liệu URL có nhãn. Tên miền tiếng Việt hợp pháp cũng có thể bị cảnh báo. Trang lừa đảo dùng HTTPS với địa chỉ ngắn có thể nhận mức thấp. Chưa huấn luyện XGBoost.

## Ảnh chụp

1. Cắt sát tin nhắn và che dữ liệu riêng tư. React gửi trực tiếp byte ảnh qua `POST /api/v1/images/extract` với Content-Type `image/png` hoặc `image/jpeg`. Không gửi tên tệp, đường dẫn hay multipart.
2. FastAPI đếm byte khi đọc, Pillow kiểm tra định dạng thật, từ chối ảnh động và xoay theo EXIF. Giới hạn 5 MiB, 10 triệu pixel và 8.192 px mỗi chiều. Ảnh xử lý trong RAM, không lưu lịch sử. Mỗi tiến trình nhận tối đa hai yêu cầu OCR đồng thời và suy luận lần lượt trên một luồng CPU.
3. PaddleOCR nhận mảng điểm ảnh BGR. Bộ phát hiện tìm vùng chữ, bộ nhận dạng Latin đọc từng vùng. Bỏ dòng có điểm dưới 0,5 rồi nối bằng xuống dòng. Đây là ngưỡng đọc chữ, độc lập với ngưỡng phân loại SMS. Lần đầu nạp mô hình có thể chậm.
4. Phản hồi chứa `text` và số dòng `lines`. Rà lại dấu, số và loại bỏ tên người gửi, giờ hoặc phần giao diện thừa. Chỉ khi bấm **Phân tích**, React mới gửi văn bản đã sửa (tối đa 2.000 ký tự) tới API SMS. Kết quả dùng nhãn gộp **rác hoặc lừa đảo**. Không tự mở URL trong ảnh.

HTTP 413 báo ảnh quá lớn, 415 sai loại, 422 ảnh hỏng hoặc không đọc được chữ, 503 khi thiếu thư viện, thiếu mô hình, xử lý lỗi hoặc quá tải. Phản hồi phân tích từ ứng dụng dùng `Cache-Control: no-store`.

## Kiểm chứng và giới hạn

Xem [kết quả PhishVN](EXTERNAL.md#url) và [phép đo CER/WER trên tiêu đề giao diện](EXTERNAL.md#ocr). Ở mức URL thấp, giao diện ghi “Chưa thấy dấu hiệu” để tránh hiểu nhầm là đã kiểm tra tính an toàn của trang.

```powershell
cd backend
$env:OCR_TEST_FONT = 'C:\Windows\Fonts\arial.ttf'
.\.venv\Scripts\python -m pytest -q tests/test_urls_ocr.py
```

Kiểm thử chặn các hàm DNS và kết nối socket của Python trong khi gọi API. Vitest kiểm tra đích gửi, việc không tạo liên kết từ đầu vào và bước sửa chữ. Khi không đặt biến font, Pytest bỏ qua ca chạy trọng số thật.

Trong kiểm tra kỹ thuật trên CPU với tiêu đề giao diện “Phân tích tin nhắn” (Arial 44 px), cả PNG và JPEG trả “Phân tích tin nhn”. Từ điển của bản Latin đã tải thiếu “ắ”. Kiểm thử tích hợp cho phép mất tối đa một ký tự ở tiêu đề này. Không tự chèn ký tự còn thiếu.

Chưa có bộ ảnh chụp thật có quyền sử dụng và bản chép tay đối chiếu. Không suy ra độ chính xác OCR từ ảnh kiểm thử giao diện. Khi có dữ liệu, chuẩn hóa Unicode NFC và khoảng trắng ở hai phía, tính CER bằng tổng số thao tác chèn, xóa và thay ký tự tối thiểu chia tổng số ký tự tham chiếu. Tính cả ảnh không đọc được như chuỗi rỗng. Báo cáo riêng số ảnh, tỷ lệ không đọc được và số lần nhãn baseline đổi giữa bản chép tay với OCR chưa sửa.
