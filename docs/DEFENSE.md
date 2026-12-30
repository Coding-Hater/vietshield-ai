# Kịch bản bảo vệ VietShield AI

Dự kiến 12 phút cho hai người, chưa tính hỏi đáp. Phân công trình bày dự kiến theo [lộ trình](ROADMAP.md). A trình bày dữ liệu và mô hình, B phụ trách ứng dụng và kiểm thử. Dùng một máy chiếu và một cửa sổ trình duyệt riêng. Không mở liên kết trong tin nhắn.

Mở [slide HTML](BAO_VE.html) ngay trong bản clone, nhấn F11 và chuyển trang bằng phím mũi tên. Có thể dùng [bản PDF](BAO_VE.pdf) khi trình chiếu trên máy khác.

Nếu chỉ có bản [demo ngoại tuyến](SETUP.md), trình diễn SMS và URL trực tiếp. Chọn tin minh họa rồi nhấn **Phân tích**. Mở phần giải thích, nêu khả năng báo nhầm và thử URL dạng IP dành cho tài liệu. Dùng [video đã ghi](demo/vietshield.webm) cho OCR, lịch sử, thống kê và chuyển mô hình. Trong phần cuối video, v4 dùng nhánh tiếng Anh do người dùng chọn thủ công.

## Chuẩn bị từ hôm trước

1. Trên máy trình bày, làm theo [hướng dẫn cục bộ](WORKSPACE.md). Chuẩn bị PostgreSQL riêng cho demo, chạy migration, kiểm tra phiên bản Python, Node và Java. Chỉ chuyển các artifact được phép dùng và xác minh hash. Không sao chép mật khẩu, cookie, môi trường ảo Windows hay CSV vào Git.
2. Dùng thư mục mô hình đúng tên như [danh mục v1](../backend/app/releases_v1.json) và [danh mục v2](../backend/app/releases_v2.json). Thiết lập Python PhoBERT và font như bên dưới. Cài [PaddleOCR](URL_OCR.md) và tải trọng số trước khi ngắt Internet. Mở sẵn báo cáo và kết quả kiểm thử cục bộ.
3. Chọn hai SMS đã được phép trình chiếu và rà lại thủ công, một tin thông thường và một tin cần xác minh. Không dùng số tài khoản, mã xác thực hay tên thật. Dùng cùng nội dung khi đổi mô hình. Nếu thiếu quyền, dùng tiêu đề giao diện “Phân tích tin nhắn” để kiểm tra thao tác, không rút kết luận về độ chính xác từ ví dụ này.
4. Chuẩn bị một PNG hoặc JPEG được phép sử dụng, cắt sát nội dung. Nếu chưa có ảnh thật đã được phép, chụp tiêu đề giao diện. Gọi đây là bài kiểm tra thao tác OCR. Giới hạn 5 MiB, 10 triệu pixel, tối đa 8.192 px mỗi chiều.
5. Chạy trong PowerShell 7 tại gốc repo sau khi cấu hình biến môi trường PostgreSQL. Lệnh kiểm tra sử dụng API nội bộ, không ghi lịch sử. Khi khởi động, ứng dụng vẫn dọn dữ liệu đã quá hạn. Mỗi dòng FAIL cần được xử lý hoặc bỏ phần tương ứng khỏi demo trực tiếp.

```powershell
$env:VIETSHIELD_PHOBERT_PYTHON = (Resolve-Path artifacts/.phobert-env/Scripts/python.exe).Path
$env:OCR_TEST_FONT = 'C:\Windows\Fonts\arial.ttf'
cd backend
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m alembic check
.\.venv\Scripts\python check_demo.py
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Trong cửa sổ thứ hai, chạy `npm ci` trong frontend khi còn mạng rồi `npm run dev`. Mở http://127.0.0.1:5173. Đặt zoom 100%, tắt thông báo. Trước giờ trình bày, thử OCR, chọn PhoBERT rồi quay lại baseline ngay trong ứng dụng để nạp sẵn trọng số. Lệnh check_demo chạy ở tiến trình khác nên không giữ mô hình cho Uvicorn. Chạy lại cả kịch bản trên máy bảo vệ, ghi tình trạng thực tế vào biên bản.

## Lời dẫn và thao tác

| Thời gian | Người | Lời dẫn và thao tác |
|---|---|---|
| 0:00–0:50 | A | “Một tin nhắn có thể giống quảng cáo hoặc thông báo ngân hàng. Hệ thống hỗ trợ quyết định khi nào cần dừng lại để xác minh. Nhãn nghiên cứu gộp rác và lừa đảo.” |
| 0:50–2:10 | A | Mở bảng dữ liệu trong báo cáo. Giải thích vì sao hai tin chỉ khác mã đơn hàng có thể gây rò rỉ. Chỉ ra 2.263 tin trong 1.942 nhóm và 454 mẫu test. |
| 2:10–3:30 | A | Mở [kết quả v2](STUDY.md), phân biệt số đo seed 42 với trung bình ba seed. Nêu cách chọn C, epoch trên validation. Chỉ ra số báo nhầm và bỏ sót trong ma trận thay vì chỉ đọc accuracy. |
| 3:30–5:00 | B | Mở Phân tích, kiểm tra trạng thái máy chủ, bật lưu. Dán SMS đã rà soát, bấm Phân tích. Đọc mức cảnh báo, mở chi tiết điểm và nêu khuyến nghị thực tế. Chỉ ra một cụm tăng hoặc giảm điểm nếu có. |
| 5:00–6:10 | B | Mở Đường dẫn. Nhập chuỗi thử nghiệm dành riêng cho kiểm thử `http://192.0.2.1` vào ô phân tích. Không mở trên thanh địa chỉ. Chỉ ra HTTP và IP trực tiếp. Đối chiếu với `https://example.invalid`. Mức thấp vẫn cần xác minh. |
| 6:10–7:30 | B | Chọn Ảnh chụp, tải PNG, bấm Trích xuất chữ. Đọc đối chiếu từng chữ có dấu với bản gốc, sửa lỗi rồi bấm Phân tích. Chỉ bước cuối mới tạo lượt lưu. |
| 7:30–9:00 | A | Vào Mô hình AI, chỉ ra phiên bản, SHA-256, seed và số mẫu. Chọn PhoBERT, chờ Đang chọn. Phân tích lại cùng SMS, đối chiếu phiên bản trả về. Không khẳng định hai mô hình luôn cho nhãn khác nhau. |
| 9:00–10:15 | B | Mở Thống kê, đổi hôm nay và 7 ngày. Giải thích biểu đồ chỉ đếm lượt lưu. Vào Lịch sử, xóa một dòng có xác nhận. Mở lại Thống kê để kiểm tra tổng giảm một lượt. Khôi phục baseline. |
| 10:15–11:20 | A | Nêu sự đánh đổi giữa macro F1, độ trễ CPU và khả năng giải thích. Minh họa mức giảm khi bỏ dấu bằng số liệu thử tự tạo. Nêu bất định theo nhóm và giới hạn của một nguồn SMS. |
| 11:20–12:00 | A | “Bước tiếp theo là tách nhãn rác và lừa đảo bằng chứng cứ độc lập, kiểm tra theo thời gian và đánh giá OCR trên ảnh thật. Nhóm chưa có bằng chứng để khẳng định hiệu quả với mọi chiến dịch.” |

## Phương án dự phòng

| Tình huống | Xử lý trên sân khấu |
|---|---|
| Không kết nối PostgreSQL | Tắt lưu. Tiếp tục suy luận văn bản và URL. Dùng biên bản kiểm thử để giải thích phần lịch sử, không dựng biểu đồ mẫu. |
| Thiếu checkpoint hoặc chuyển phiên bản lỗi | Dùng phiên bản đã nạp. Mở bảng thực nghiệm có ghi cấu hình. Phân biệt kết quả đo trước đó với suy luận trực tiếp. |
| OCR không đọc được | Cắt sát, dùng ảnh rõ hơn. Nếu vẫn lỗi thì nhập tay, nói rõ bước nào bị bỏ qua. |
| Kết quả khác dự kiến | Giữ kết quả, kiểm tra phiên bản, dấu tiếng Việt, thông tin đã che và văn bản có bị cắt. Không đổi ví dụ để che lỗi. |
| Hết thời gian | Giữ phần nhãn gộp, bản chia nhóm, ma trận, một lượt SMS và giới hạn. Bỏ phần đổi khoảng ngày và OCR. |

## Câu hỏi hội đồng có thể đặt

**Tại sao chọn macro F1?** Hai lớp có kích thước khác nhau. Dự đoán tất cả hợp lệ vẫn đạt accuracy 70,93% nhưng bỏ sót cả 132 mẫu dương. Macro F1 cho hai lớp trọng số như nhau.

**Vì sao không chia ngẫu nhiên từng dòng?** Khi cùng mẫu SMS xuất hiện ở hai tập, mô hình có thể nhớ câu mẫu. Nhóm liên thông được giữ nguyên qua các tập. Cách này vẫn có thể bỏ sót diễn đạt khác của cùng chiến dịch.

**Vì sao điểm cao vẫn có thể là tin thật?** Điểm mô hình được học từ nhãn gộp và chưa được hiệu chỉnh xác suất. Tin hợp lệ cũng có thể chứa từ ngữ quảng cáo hoặc yêu cầu xác minh.

**Có thể dùng điểm URL và điểm SMS để tính trung bình không?** Hai thang đo khác nhau. URL đếm tín hiệu tĩnh, SMS dùng mô hình học từ nhãn. Hiện chưa có tập đa phương thức để kiểm định phép gộp.

**Tại sao giữ baseline?** Thời gian CPU thấp, giải thích được từng n-gram, không cần JVM. PhoBERT đạt macro F1 cao hơn ở lần đo đã công bố nhưng tốn tài nguyên hơn.

**Tin nhắn có gửi đi đâu không?** Trình duyệt gửi dữ liệu đến backend để xử lý. Luồng demo dùng máy chủ cục bộ, chỉ lưu kết quả tối thiểu khi bật. Người dùng chung hồ sơ trình duyệt có thể xem lịch sử của nhau.

**Mô hình có phân biệt giả danh ngân hàng và tuyển dụng không?** Chưa. FR-04 thiếu bộ nhãn theo loại đã thẩm định. Nhóm không suy diễn loại lừa đảo từ vài từ khóa.
