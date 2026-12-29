# Tuần 13–14 · Lịch sử, thống kê và phiên bản AI

## Khởi động

Với Compose, backend tự chạy Alembic trước Uvicorn. Xem [README](../README.md) để tạo cấu hình. Compose mặc định phục vụ baseline khi có artifact. PhoBERT dùng môi trường riêng trên máy huấn luyện.

Khi chạy trực tiếp trên Windows, chuẩn bị PostgreSQL và tài khoản có quyền tạo bảng trong database của dự án. Trong PowerShell 7 ở thư mục gốc, đặt thông tin PostgreSQL theo README, sau đó chạy như sau.

```powershell
$env:POSTGRES_PASSWORD = Read-Host 'Mật khẩu PostgreSQL' -MaskInput
# Chỉ bật khi đã có môi trường và checkpoint cục bộ được xác minh
$env:VIETSHIELD_PHOBERT_PYTHON = (Resolve-Path artifacts/.phobert-env/Scripts/python.exe).Path
Set-Location backend
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m alembic check
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Chạy React ở cửa sổ khác bằng `npm run dev` trong frontend. Luôn mở cùng địa chỉ host. Cookie của localhost và 127.0.0.1 tách biệt. Khi không cấu hình PostgreSQL, vẫn phân tích được và tra cứu danh mục từ snapshot. Lỗi lưu trả `history=unavailable` kèm kết quả phân tích. Readiness chỉ đo kết nối DB, cần chạy migration để dùng lịch sử.

## Quyền riêng tư và vòng đời bản ghi

- **Lưu kết quả** mặc định tắt và đặt lại khi tải lại trang. Khi bật, React gửi `X-Save-History: 1` cho mỗi phân tích SMS hoặc URL. Dữ liệu từ ảnh chỉ được tính sau bước xác nhận phân tích văn bản, qua `X-Input-Kind: image`. Loại này do client khai báo nên thống kê chỉ phản ánh hoạt động sử dụng. Lỗi đầu vào và thao tác trích chữ không tạo bản ghi.
- Lần lưu thành công đầu tiên cấp khóa ngẫu nhiên 32 byte qua cookie HttpOnly, SameSite Strict, phạm vi /api/v1. Cookie có hạn 30 ngày kể từ lần lưu gần nhất. PostgreSQL lưu SHA-256 của khóa. Đọc, tổng hợp và xóa đều lọc theo khóa. Thiếu khóa trả 401. Xóa ID không thuộc khóa trả 404. Đây là phân quyền theo trình duyệt dùng cho MVP cục bộ. Những người dùng chung hồ sơ trình duyệt có thể xem cùng lịch sử. Xóa cookie làm mất quyền truy cập nhưng không xóa dữ liệu trên máy chủ.
- Bảng analysis_runs chỉ giữ UUID, mã chủ sở hữu, thời gian, loại đầu vào, mức cảnh báo, phiên bản, nhãn và điểm khi có. Không lưu tin nhắn, URL, ảnh, chữ OCR, tên tệp hay đặc trưng giải thích. Bản ghi quá 30 ngày bị loại khỏi truy vấn ngay, được dọn khi backend khởi động và mỗi giờ khi hoạt động. Có thể xóa từng dòng sớm hơn bằng nút xác nhận.
- Lịch sử và biểu đồ chỉ phản ánh lượt đã lưu. Mỗi lượt tính một lần. Dashboard nhóm theo ngày Việt Nam (Asia/Ho_Chi_Minh), loại và mức. Mốc 7 ngày gồm hôm nay và sáu ngày trước. Các ngày trống không vẽ thanh. Không suy ra số vụ lừa đảo thực tế từ mức cao.

## API trong /api/v1

| Phương thức và đường dẫn | Hành vi |
|---|---|
| GET /history?page=1&size=10 | Mới nhất trước, tối đa 50 dòng, trả items và has_more |
| DELETE /history/{id} | Xóa bản ghi thuộc phiên, trả 204 |
| GET /dashboard?days=7 | Từ 1 tới 30 ngày, trả total và groups |
| GET /models | Danh mục có cấu hình, số đo test, mã SHA-256, trạng thái cấu hình và lựa chọn |
| POST /models/{version}/select | Cần header X-VietShield bằng 1. Kiểm tra nạp trước khi đặt cookie phiên vs_model. Trả 503 nếu không nạp được, giữ nguyên lựa chọn cũ |

## Chuyển và kiểm chứng mô hình

Mở **Mô hình AI**, chọn phiên bản, rồi phân tích tin nhắn và kiểm tra mã ở cuối kết quả. Có thể quay về baseline bằng cùng thao tác. Lựa chọn áp dụng cho tất cả tab trong phiên trình duyệt, không đổi cấu hình chung. URL mới dùng `url-rules-v2`. Lịch sử cũ giữ phiên bản đã dùng khi phân tích.

Danh mục [v1](../backend/app/releases_v1.json) và [v2](../backend/app/releases_v2.json) lấy từ báo cáo huấn luyện, cùng bản chia nhóm 454 mẫu test, seed 42. Migration 0001 ghi v1 vào model_versions, 0003 thêm hai mô hình v2. Khóa ngoại sẽ chặn hạ phiên bản khi lịch sử còn tham chiếu v2. Phiên mới ưu tiên baseline v2 đã xác minh, sau đó đến baseline v1. Lựa chọn cụ thể trong cookie luôn được tôn trọng. Không chỉnh sửa snapshot cũ khi thêm phiên bản. Cần báo cáo thật, adapter suy luận, hash mới, migration bổ sung và kiểm thử chuyển về phiên bản trước. Giao diện không nhận tệp thực thi hoặc đường dẫn tùy ý.

- Baseline xác minh byte Joblib khi khởi động. PhoBERT kiểm tra checkpoint safetensors, từ điển, cấu hình và VnCoreNLP theo SHA-256 trước khi nạp vào tiến trình CPU riêng. Chỉ đặt biến Python tới môi trường tin cậy có Java, PyTorch, Transformers và py-vncorenlp theo [báo cáo](PHOBERT_REPORT.md). Cần `artifacts/vs-public-sms-v1-phobert/checkpoint` hoặc `artifacts/vs-public-sms-v2-phobert/checkpoint` tương ứng và `artifacts/vncorenlp` đúng như snapshot. Lần chọn đầu có thể chậm. Tiến trình giữ mô hình đến khi backend dừng.
- PhoBERT dùng tách từ, tối đa 128 token và softmax lớp rác hoặc lừa đảo. Nhãn lấy theo lớp điểm lớn hơn. Ngưỡng riêng theo validation là 0,0089 và 0,69 cho PhoBERT v1, 0,40 và 0,64 cho baseline v1. Xem [phân bố và giới hạn v1](THESIS.md) và [đánh giá v2](SMS_V2.md). Chỉ baseline giải thích đóng góp từng cụm ký tự.
- Migration 0002_risk_policy lưu phiên bản bộ ngưỡng với mỗi bản ghi mới. Dòng cũ giữ nguyên mức cảnh báo và để trống trường này. Không tính lại lịch sử.

## Kiểm thử

Dùng database kiểm thử riêng đã chạy migration. Đặt RUN_POSTGRES_TESTS=1, đường dẫn Python PhoBERT như trên và OCR_TEST_FONT theo [hướng dẫn OCR](URL_OCR.md) để bật đủ các kiểm thử tích hợp. Chạy `python -m pytest -q` trong backend bằng môi trường ảo, `npm test` và `npm run build` trong frontend. Bài kiểm thử tích hợp tạo bản ghi trong database kiểm thử. Không chạy downgrade trên database chứa lịch sử cần giữ.
