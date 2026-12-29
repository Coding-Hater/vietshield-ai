# Câu hỏi phỏng vấn VietShield AI

## Giai đoạn 2 · Thí nghiệm

1. **Seed huấn luyện khác seed chia tập thế nào?** Seed chia tập quyết định nhóm nào vào train, validation và test. Ở đây giữ nguyên CSV rồi thay seed huấn luyện để cô lập dao động do khởi tạo và tối ưu.
2. **Vì sao baseline không dao động?** Bộ giải L-BFGS nhận cùng đầu vào và cùng tham số. Độ lệch chuẩn bằng 0 ở ba lần chạy không cho biết mô hình sẽ ổn định khi thay nguồn SMS.
3. **Macro-F1 cao có đảm bảo điểm tin cậy?** Macro-F1 đo nhãn sau khi đặt mốc. Reliability diagram so điểm trung bình với tỷ lệ dương thật. Cùng nhãn dự đoán vẫn có thể đi kèm hai mức hiệu chỉnh khác nhau.
4. **Vì sao không so điểm teencode với toàn bộ test?** Chỉ một phần tin chứa từ trong từ điển. So trước và sau trên đúng phần này để loại ảnh hưởng của khác biệt thành phần mẫu.
5. **Có thể gọi một nhóm lỗi là nguyên nhân không?** Chưa. Việc tin sai chứa từ quảng cáo chỉ gợi ý một giả thuyết. Cần người rà soát độc lập và phép thử kiểm soát trước khi kết luận.

## Giai đoạn 3 · Trình bày và tái lập

1. **Vì sao báo cáo cả v1 và v2?** V1 là đối chứng. V2 sửa che dữ liệu và huấn luyện lại. Giữ nguyên nhóm, nhãn và tập cho phép nhận biết thay đổi nào thực sự diễn ra.
2. **Model Card khác Data Card ở đâu?** Model Card cho biết mô hình dùng vào việc gì, chỉ số và giới hạn vận hành. Data Card mô tả nguồn, quyền sử dụng, nhãn, cách chia và rủi ro riêng tư.
3. **Dùng gì để kiểm tra số liệu công bố?** Đối chiếu SHA-256, các tệp RECHECK, sáu báo cáo huấn luyện và STUDY.json. Khi thiếu trọng số, chỉ có thể kiểm tra tính nhất quán của tệp công khai.
4. **Có thể kết luận hệ thống phát hiện riêng lừa đảo không?** Không. Nhãn gộp cả quảng cáo. Đánh giá riêng cần bộ nhãn chi tiết đã thẩm định.
5. **Có nên đưa trọng số vào Git cho nhà tuyển dụng chạy ngay?** Dự án giữ trọng số ngoài Git. Có thể xem quy trình huấn luyện, danh mục và kết quả đã đo. Khi có quyền sử dụng trọng số, xác minh mã băm trước khi nạp.
