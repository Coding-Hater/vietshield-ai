# Mở rộng mẫu SMS độc lập · giao thức trước khi chấm

Mục tiêu là kiểm tra khả năng chuyển nguồn của các mô hình **đã khóa** trên SMS lừa đảo và đối chứng tiếng Việt. Nguồn là hồ sơ công khai, thông báo của tổ chức và phản ánh có dẫn lại nội dung tin thực tế. Đây là mẫu có chủ đích, không có khung lấy mẫu thuê bao để suy rộng cho cả nước.

## Tiêu chí nhận mẫu

- Tìm cả hai lớp trong các mảng tài chính, viễn thông, dịch vụ công, mua bán và sinh hoạt. Tìm cả tin không dấu, tin ngắn, thông báo giao dịch, tin có liên kết và các tin có từ ngữ dễ gây nhầm. Không mở liên kết bên trong SMS. Ghi chủ đề, năm công bố nếu xác định được, kênh, căn cứ nhãn và nguồn bài. Giữ nguyên phần trích đã che. Không dịch, sinh tin, bổ sung đoạn thiếu hay đưa tiêu đề vào nội dung.
- **Mức A** cần nguồn gốc là tổ chức gửi hoặc bị mạo danh, kết luận cơ quan chức năng, hoặc bài có xác nhận cụ thể của bên liên quan. **Mức B** cần bài báo dẫn trường hợp có thật kèm bằng chứng độc lập với câu chữ trong tin, như giao dịch đã phát sinh, phản ánh người nhận có kiểm tra lại, hoặc tường thuật điều tra. Nhãn dương khi có hành vi giả mạo, dụ chuyển tiền, lấy thông tin hoặc trục lợi được nguồn xác định. Nhãn âm khi có căn cứ tin do tổ chức hoặc người gửi thật phát đi và không có bằng chứng lừa đảo. Không đồng nhất quảng cáo với lừa đảo.
- Loại nguồn chỉ có lời minh họa, mẫu hướng dẫn chưa có dấu hiệu phát hành thực tế, cuộc gọi, email, ứng dụng chat, quảng cáo không rõ tính chính đáng và nhãn chưa chắc chắn. Ghi riêng khi nguồn chỉ xác định tin qua số di động hoặc tổng đài mà không ghi rõ SMS. Không tính hai bài đăng lại là hai xác nhận độc lập.
- Tối đa một đại diện cho cùng sự việc hoặc mẫu chiến dịch. So sánh với cả 9.211 dòng nguồn cũ và **toàn bộ 36 bản chép** của [đợt đầu](REPORTED_SMS.md), cả mẫu đã loại. Chặn địa chỉ bài cũ và vụ việc đã biết. Áp dụng khóa sau che, mẫu câu, mẫu bỏ dấu, Jaccard cụm ba ký tự từ 0,85 cho mẫu dài ít nhất 24 ký tự. Bổ sung kiểm tra bảo thủ trên khóa bỏ dấu không chứa mã che, Jaccard từ 0,65 cho chuỗi dài ít nhất 24 ký tự. Loại cả thành phần liên thông nếu chạm dữ liệu cũ hoặc có nhãn mâu thuẫn. Khi còn nhiều tin ưu tiên mức A, sau đó chọn theo SHA-256 cố định với seed 42.
- Khóa danh mục, nhãn, mã băm của bản chép, tập đã lọc và cấu hình trước khi dự đoán. Chỉ xuất siêu dữ liệu và số tổng hợp. Quyền nội dung thuộc bên công bố. Không phân phối lại bản chép.

## Đo lường

1. **Kết quả chính** tính riêng trên nhóm mới. Báo cáo thành phần theo lớp, lĩnh vực, năm, căn cứ và kênh. Đối chiếu mức A riêng, báo cáo số phát hiện và báo nhầm theo mẫu số thực tế. Không coi các nguồn đăng báo hoặc các seed là các thuê bao độc lập.
2. Giữ [khóa mô hình](MULTISEED_LOCK.json) với TF-IDF v2 cố định, ba cặp seed 17, 42, 73 của PhoBERT và ba lần fit TF-IDF v3 đã chốt. Không học thêm, không chọn seed, không thay ngưỡng nhị phân 0,5 hoặc ngưỡng phục vụ. Áp dụng lại [giao thức ghép cặp](MULTISEED_PROTOCOL.md) với 10.000 lượt bootstrap phân tầng theo nhãn trên các nhóm mới, seed 42. Macro-F1, precision và recall báo cáo theo từng seed và trung bình, độ lệch chuẩn mẫu. Không mở các tập test huấn luyện trước.
3. **Kết quả bổ sung** trên toàn bộ tập mở rộng bằng cách cộng ma trận cùng họ, cùng phiên bản và cùng seed với [đợt 21 tin](MULTISEED_RESULTS.json), rồi tính lại chỉ số. Không lấy trung bình hai F1. Không dùng lại điểm cũ như bằng chứng mới. Không đổi phiên bản phục vụ theo kết quả này.

Trước khi chạy, bổ sung phép đối chiếu trên những tin mới có nguồn ghi rõ SMS. Báo cáo ma trận theo seed cho lát cắt này và mức A, không cộng hai lát cắt vì chúng giao nhau.
