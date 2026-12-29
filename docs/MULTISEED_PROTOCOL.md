# Giao thức so sánh nhiều seed của SMS v3

Chốt trước khi huấn luyện bổ sung. Mục tiêu là đo độ ổn định khi đổi seed và kiểm tra khả năng chuyển sang SMS lừa đảo tiếng Việt từ nguồn khác.

- Giữ [bản chia v3](V3_SPLIT.json) và [quy tắc chọn theo validation](V3_PROTOCOL.md). Dùng seed huấn luyện 17, 42, 73. Không đổi seed chia nhóm 42. Dùng lại [lần chạy 42](V3_SELECTION.json) đã khóa. Chạy riêng 17 và 73. Không lấy seed tốt nhất.
- Mỗi PhoBERT v3 bắt đầu từ đúng checkpoint v2 cùng seed đã có. Giữ AdamW, hai epoch, tốc độ học 0,00001, batch 8, 128 token. Thay seed khởi tạo bộ sinh số ngẫu nhiên, dropout và thứ tự minibatch. Dùng một baseline v2 cố định làm mốc cho cả ba lần fit TF-IDF v3. L-BFGS có thể cho cùng nghiệm ở mọi seed.
- Chọn riêng theo họ và seed, tối đa hóa trung bình đều Macro-F1 của hai validation với mức giảm cho phép trên nguồn cũ là 0,02. Nếu không đạt thì giữ v2. Khóa SHA-256 của cả ba lựa chọn trước khi chấm. Không dùng test 454 tin, 500 nhóm spam, thormia hoặc 712 nhóm xác nhận trước để chọn hay huấn luyện. Không báo cáo lại chúng như dữ liệu mới.
- Chỉ dùng tin thật hoặc tin được nguồn công bố là SMS thực. Loại dữ liệu tạo sinh, bản dịch, thoại và dòng không có căn cứ cho nhãn. Đối chiếu trùng, gần trùng và mẫu câu bỏ dấu với các nguồn v2, v3, kể cả mẫu từng đánh giá. Mỗi nhóm giữ một đại diện theo thứ tự băm cố định. Chốt nguồn, cách lọc, số lượng, mã băm và điều kiện sử dụng trước khi dự đoán. Không truy cập liên kết trong tin. Chỉ công bố số tổng hợp.
- Cố định ngưỡng nhị phân 0,5. Cùng đầu vào cho mọi bản. Ghi số vector 0 của TF-IDF và dùng hệ số chặn đã học cho điểm ngoại tuyến. Báo cáo chênh lệch ghép theo seed, trung bình và độ lệch chuẩn mẫu (mẫu số 2). Với hai lớp, báo cáo ma trận, precision, recall, Macro-F1. Nếu chỉ có SMS lừa đảo, chỉ đo số phát hiện, bỏ sót và recall. Không bổ sung tin âm giả hoặc tái sử dụng mẫu đã chấm để tính F1.
- Độ lệch theo seed trên cùng tin không đo sai số lấy mẫu. Nếu nguồn ít tin, không kết luận khả năng triển khai. Không thay đổi ứng dụng hoặc điều chỉnh ngưỡng sau khi xem điểm.

## Chốt phân tích trước khi chấm

[Tập trích dẫn đã sàng lọc](REPORTED_SMS.md) có hai lớp. Đo cả ba cặp trên đúng 21 tin. Với mỗi họ, lấy trung bình ba chênh lệch Macro-F1 ghép cặp v3 trừ v2. Để mô tả độ nhạy với việc lấy mẫu, dùng bootstrap phân tầng 10.000 lần, seed 42. Mỗi lần lấy có hoàn lại 14 nhóm dương và 7 nhóm âm, áp dụng cùng các chỉ số cho cả ba seed và hai phiên bản, tính lại trung bình chênh lệch rồi lấy phân vị 2,5% và 97,5%. Không coi 63 dự đoán là 63 tin độc lập. Khoảng này có điều kiện theo mẫu và cơ cấu lớp đã chọn.
