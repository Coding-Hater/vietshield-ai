# Yêu cầu VietShield AI

## Chức năng và tiêu chí nghiệm thu

| Mã | Chức năng | Tiêu chí nghiệm thu | Trạng thái |
| --- | --- | --- | --- |
| FR-00 | Nền tảng kiểm tra trạng thái | API health HTTP 200. Readiness trả HTTP 200 khi PostgreSQL kết nối được và 503 khi không sẵn sàng. React hiển thị trạng thái thực. | Có mã và kiểm thử |
| FR-01 | Phân tích tin nhắn tiếng Việt | Trả nhãn và điểm của artifact có phiên bản. Từ chối đầu vào rỗng hoặc quá giới hạn. Trả lỗi rõ ràng khi thiếu mô hình. | MVP dùng nhãn gộp rác/lừa đảo |
| FR-02 | Phân tích URL | Chỉ dùng đặc trưng tĩnh. Kiểm thử URL sai định dạng và việc không phát sinh truy cập mạng từ đầu vào. | [Đã đo trên PhishVN](EXTERNAL.md#url), recall thấp |
| FR-03 | Phân tích ảnh chụp | Trích xuất văn bản bằng PaddleOCR. Trả trạng thái rõ ràng khi ảnh không hợp lệ hoặc không đọc được. | Đã tích hợp, cần rà chữ có dấu và đo trên ảnh thật |
| FR-04 | Phân loại hình thức lừa đảo | Trả nhóm theo bộ nhãn đã thống nhất và hỗ trợ nhóm chưa xác định. Có số mẫu và chỉ số theo nhóm. | Dự kiến |
| FR-05 | Đánh giá rủi ro | Có ngưỡng được chọn trên validation, có phiên bản và mô tả ý nghĩa từng mức. | Đã chọn và lưu phiên bản ngưỡng riêng cho hai mô hình SMS |
| FR-06 | Giải thích dự đoán | Nêu các đặc trưng ảnh hưởng và chiều tác động trên mẫu đầu vào. Có trường hợp kiểm tra giải thích. | Đã triển khai cho baseline tuyến tính |
| FR-07 | Biện pháp phòng tránh | Trả hướng dẫn tiếng Việt tương ứng với loại hoặc mức cảnh báo. | Đã triển khai theo mức rủi ro |
| FR-08 | Lịch sử phân tích | Chỉ người được cấp quyền đọc hoặc xóa bản ghi. Có phân trang và chính sách lưu giữ. | Đã kiểm thử quyền theo trình duyệt, 30 ngày |
| FR-09 | Dashboard | Tổng hợp từ bản ghi thực theo thời gian, loại đầu vào và mức rủi ro. Hiển thị trạng thái rỗng. | Đã kiểm thử trên PostgreSQL |
| FR-10 | Phiên bản và đánh giá mô hình | Tra cứu phiên bản, dữ liệu, thiết lập và kết quả đo. Có quy trình chọn lại artifact đã xác minh. | Đã thử chuyển baseline và PhoBERT cục bộ |

## Yêu cầu xuyên suốt

- Giao diện tiếng Việt, phản hồi dễ hiểu, dùng được bằng bàn phím và có trạng thái tải, lỗi hoặc dữ liệu rỗng.
- Ưu tiên công cụ miễn phí, mã nguồn mở. Huấn luyện trên Colab và kiểm tra khả năng suy luận bằng CPU khi demo.
- Tách cấu hình khỏi mã, giữ bí mật và dữ liệu nhạy cảm ngoài Git, có kiểm thử hồi quy cho API và giao diện.
- Dùng dữ liệu thu thập hợp lệ, đã ẩn danh và có nguồn gốc. Báo cáo chỉ số đo được. Ghi rõ bộ dữ liệu và cấu hình để tái lập.
- Chạy kiểm thử trước khi nghiệm thu từng giai đoạn. Ghi nhận rõ kiểm tra đã chạy, kết quả và giới hạn môi trường.
