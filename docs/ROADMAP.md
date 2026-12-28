# Lộ trình 16 tuần

Sinh viên A phụ trách dữ liệu và mô hình. Sinh viên B phụ trách ứng dụng và kiểm thử tích hợp. Hai thành viên cùng rà soát dữ liệu, tiêu chí đánh giá và chuẩn bị bảo vệ.

| Tuần | Đầu việc chính | Bằng chứng nghiệm thu |
| --- | --- | --- |
| 1–2 | Nền tảng, yêu cầu, phát triển cục bộ, Docker và CI | Pytest, Vitest, build và smoke test Compose. Chạy qua CI khi có quyền truy cập repository. |
| 3–4 | [Quy trình nguồn dữ liệu, gán nhãn, ẩn danh và nhóm mẫu](DATASET.md) | Đã tạo bản chia theo nhóm từ SMS công khai và kiểm tra nhãn gộp. Chưa gán nhãn độc lập để tách riêng lừa đảo. |
| 5–6 | Baseline TF-IDF và Logistic Regression | Đã chạy baseline cục bộ và lưu [kết quả validation và test](BASELINE_REPORT.md). Rà soát riêng tư toàn bộ bản phát hành trước khi dùng trên Colab. |
| 7–8 | [MVP văn bản](MVP.md) trên FastAPI và React | Có luồng nhập và phân tích, ba mức rủi ro, giải thích tuyến tính và khuyến nghị. Phản hồi thiếu artifact được kiểm thử riêng. |
| 9–10 | [PhoBERT và so sánh với baseline](PHOBERT_REPORT.md) | Đã fine-tune PhoBERT cục bộ và đối chiếu trên cùng 454 mẫu test. Macro F1 đạt 96,28% với PhoBERT và 93,90% với baseline. |
| 11–12 | URL thụ động và OCR nếu MVP đạt nghiệm thu | Kiểm tra không truy cập mạng từ URL, chất lượng trích xuất OCR và lỗi đầu vào ảnh. |
| 13–14 | Lịch sử, dashboard và quản lý phiên bản mô hình theo mức ưu tiên | Migration PostgreSQL, quyền truy cập, số liệu tổng hợp từ bản ghi thực và thử chuyển phiên bản. |
| 15–16 | Hoàn thiện hệ thống và báo cáo | Diễn tập bảo vệ, demo trên máy khác, xác minh khả năng tái lập và ghi giới hạn nghiên cứu. |

Nếu chậm tiến độ, giữ ưu tiên theo thứ tự dữ liệu có nguồn gốc, baseline đo thực tế, MVP văn bản, so sánh PhoBERT và các chức năng mở rộng. Trạng thái từng chức năng được cập nhật trong [yêu cầu](REQUIREMENTS.md).
