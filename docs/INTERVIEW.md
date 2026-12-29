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

## Phỏng vấn kỹ thuật về bản demo

1. **Không có trọng số trên Git thì demo lấy mô hình ở đâu?** Lệnh `python demo.py --download` kiểm mã băm của CSV, dựng lại bản chia v2 và fit TF-IDF với Logistic Regression trên train. Cấu hình giống bản tham chiếu, nhưng cần phân biệt mô hình trong RAM với tệp joblib đã đối chiếu SHA-256.
2. **Vì sao PhoBERT có F1 phân loại cao hơn mà cảnh báo từ mức trung bình lại kém chính xác hơn?** Hai phép đo dùng mốc khác nhau. Khi tính cả vùng trung bình, PhoBERT báo nhầm 20 lần và bỏ sót 4, baseline báo nhầm 18 và bỏ sót 8. Cần cân nhắc chi phí của hai kiểu lỗi.
3. **Vì sao nhân đôi dữ liệu rồi đặt trọng số 0,5?** Giữ tổng trọng số huấn luyện cho mỗi SMS để giảm ảnh hưởng lên mức phạt tương đối của Logistic Regression. Từ điển và IDF vẫn thay đổi.
4. **Vì sao API chạy mà mô hình chưa sẵn sàng?** Tiến trình FastAPI có thể phản hồi dù thiếu trọng số. Kiểm tra riêng mô hình của phiên bằng `/api/v1/ready/sms`. Kiểm tra này không thay thế việc thử một yêu cầu suy luận.
5. **Tại sao tám luồng cho thông lượng cao hơn nhưng p95 cũng tăng?** Các yêu cầu có thể chờ đến lượt xử lý và cạnh tranh CPU. Cần đo lại trên máy riêng với độ dài tin đa dạng trước khi đặt cam kết độ trễ.

## Phỏng vấn về đánh giá ngoài nguồn

1. **Vì sao không lấy test.csv của tác giả làm kiểm định độc lập?** Các dòng đó đã có trong full_dataset.csv. Bản chia lại có thể dùng chính chúng cho train. Cần đối chiếu với toàn bộ nguồn ban đầu.
2. **Vì sao không kết hợp hai tập ngoài thành một chỉ số?** Một tập đo benign/scam, tập kia đo ham/spam. Hai định nghĩa và tỷ lệ lớp dương khác nhau. Cộng gộp khiến kết quả phụ thuộc tỷ lệ phối trộn tùy ý.
3. **Độ phủ n-gram thấp có chắc gây báo nhầm?** Chưa. Dấu của hệ số và tổng đóng góp quyết định nhãn. Cần một tập phát triển mới và so sánh theo các nhóm có độ dài tương đương để kiểm tra giả thuyết.
4. **Có nên hạ ngưỡng để tăng recall trên thormia?** Dùng chính bộ kiểm định để chỉnh ngưỡng sẽ làm mất tính khách quan của lần đánh giá sau. Cần chọn chi phí lỗi, xây dựng validation riêng và giữ một tập kiểm định mới.
5. **Mức URL thấp có ý nghĩa gì?** Chưa có quy tắc nào khớp. Trên phần PhishVN đã đo, 2.234 bản ghi phishing vẫn được xếp thấp. Cần xác minh qua kênh chính thức.
