# Tập thử SMS trích dẫn công khai · reported-sms-v1

[Đợt thứ hai](SMS_EXTENSION.md) đối chiếu cả 36 bản chép của đợt này trước khi bổ sung 20 nhóm sau hiệu đính.

**Phạm vi.** Đây là mẫu thuận tiện do dự án tổng hợp từ các SMS được cơ quan, báo chí hoặc người nhận thuật lại. Mới đối với quy trình huấn luyện và đánh giá. Một số bài đã xuất bản nhiều năm trước. Không có quyền truy cập hộp thư của người nhận, nhật ký nhà mạng hoặc kết luận điều tra riêng cho từng tin.

[36 bản ghi nguồn, chủ đề và nhóm](REPORTED_SMS_SOURCES.json) · [Quyết định giữ hoặc loại, mã băm](REPORTED_SMS_SPLIT.json) · [Mã xử lý ngoại tuyến](../dataset_pipeline/reported_sms.py) · [Giao thức](MULTISEED_PROTOCOL.md)

## Cách lấy mẫu và gán nhãn

1. Tra cứu các thông báo, bài báo và trích đoạn được lập chỉ mục bằng từ khóa tiếng Việt về SMS mạo danh, cảnh báo lừa đảo, các phản ánh đã nhận tin, tin dịch vụ và thông báo gửi tới thuê bao. Giữ phần trích SMS, không đưa tiêu đề, lời giải thích của bài báo, nhãn hoặc tên nguồn vào đầu vào. Loại bài chỉ mô tả thủ đoạn, ví dụ giả định, thoại, hội thoại mạng xã hội và các kho sinh tin. Có 36 trích dẫn từ 32 tài liệu. Không cân bằng lại theo nhãn.
2. Nhãn dương bao gồm giả danh ngân hàng, trục lợi qua cước, giải thưởng giả, mạo danh cơ quan và các thủ đoạn khác mà nguồn xác định là lừa đảo. Ví dụ gồm [cảnh báo của BHXH Việt Nam](https://baohiemxahoi.gov.vn/tintuc/Pages/hoat-dong-he-thong-bao-hiem-xa-hoi.aspx?CateID=0&ItemID=17577&OtItem=date) và [tin mạo danh ACB được Thanh Niên ghi nhận](https://thanhnien.vn/canh-bao-tin-nhan-gia-mao-hack-tai-khoan-zalo-va-ngan-hang-1851073224.htm).
3. Nhãn âm là SMS dịch vụ, cảnh báo hoặc thông báo được nguồn xác nhận do tổ chức gửi. Chẳng hạn [tin của nhà mạng đăng trên cổng Bộ](https://mst.gov.vn/bo-thong-tin-va-truyen-thong-yeu-cau-nha-mang-gui-tin-nhan-tuyen-truyen-noi-dung-thong-diep-cua-thu-tuong-197112710.htm) và cảnh báo chính thức của ACB trong [bài về tin mạo danh ngân hàng](https://tgs.vn/dong-chay/can-trong-voi-tin-nhan-sms-mao-danh-ngan-hang-dang-quay-tro-lai/). Hai tin M35 và M36 do hệ thống thật gửi nhầm, gồm [cảnh báo bão gửi lại](https://dantri.com.vn/thoi-su/loi-ky-thuat-khien-nhieu-nguoi-dan-nhan-tin-nhan-canh-bao-bao-tu-nam-2024-20260624182254195.htm). Nội dung có thể sai dù người gửi không nhằm lừa đảo.
4. Gán nhãn theo ngữ cảnh nguồn trước khi dự đoán. Không có hai người chú giải độc lập. Một số trích dẫn bị rút gọn, thêm dấu, ẩn số hoặc thay một phần liên kết bởi bên xuất bản. Bản chép không phục dựng phần thiếu. Chỉ dùng phần trích có sẵn, không tự viết SMS. Nguồn đôi khi chỉ ghi “tin nhắn điện thoại”, không thể kiểm chứng giao thức vận chuyển của từng bản.
5. Không dùng lại nguồn [Thormia](https://github.com/Thormia/Vietnamese-Scam-Message-Detection) mà tác giả mô tả là dữ liệu do AI tạo, hoặc [nghiên cứu nội dung PhishVN](https://zenodo.org/records/23634300) dùng tin mô phỏng. Các mẫu được phát hành lại từ bộ gốc cũng không phải nguồn độc lập.

## Lọc trùng trước khi chấm

Đặt cùng nhóm các trích dẫn có cùng vụ việc hoặc cùng khuôn tin rõ rệt, kể cả một số mẫu khác nguồn. Trên văn bản đã che, nối tiếp những nhóm có cùng khóa chuẩn hóa, cùng mẫu chữ hoặc mẫu bỏ dấu. Với chuỗi mẫu dài ít nhất 24 ký tự, nối nếu Jaccard của tập cụm ba ký tự từ 0,85 trở lên, xét cả có và không dấu. Đối chiếu với toàn bộ 2.991 bản gốc, 5.819 dòng ham/spam và 401 dòng thormia, kể cả dòng từng bị loại. Không dùng kết quả dự đoán để chọn tin.

| Bước | Số trích dẫn |
|---|---:|
| Ban đầu | 36 |
| Loại cả nhóm liên quan nguồn cũ | 11 |
| Loại thêm bản dư trong nhóm | 4 |
| Còn lại, mỗi nhóm một tin | 21 |

Trong mỗi nhóm đồng nhất nhãn, chọn tin có SHA-256 nhỏ nhất của chuỗi `42|<văn bản đã che>`. Không có nhóm xung đột nhãn còn lại. Tập chốt có **14 tin dương, 7 tin âm**. Chưa thể loại trừ cùng chiến dịch hoặc cùng nguồn tin thứ cấp khi cách diễn đạt khác nhau. Các tin âm thiên về thông báo tổ chức. Độ dài, dấu tiếng Việt và cách biên tập có thể trở thành dấu hiệu thay cho ý định. Không dùng tỉ lệ 14/21 để suy ra tần suất lừa đảo hay precision ngoài thực tế.

## Quyền sử dụng và khả năng tái lập

Quyền đối với từng bài thuộc bên xuất bản tương ứng. Chưa xác minh quyền phân phối lại toàn bộ bản chép. Chỉ dùng trích dẫn cho đối chiếu nghiên cứu cục bộ, không huấn luyện, không phát hành nội dung hoặc trọng số. Không truy cập địa chỉ trong tin. Liên kết trong danh mục là địa chỉ tài liệu nguồn. Mã chỉ đọc tệp, không tải nội dung.

Tệp riêng `data/external/reported-sms-v1/transcripts.json` ánh xạ mã M01–M36 đến văn bản trích. Trước khi lưu, bỏ đánh dấu liên kết của công cụ tìm kiếm, thay liên kết bằng `[URL]`, che chuỗi số điện thoại dài và tên riêng nhận diện được. Chạy tiếp cùng bước kiểm tra và che thông tin v2. Chưa kiểm toán thủ công toàn bộ quyền và thông tin còn sót.

Từ gốc dự án, khi có bản chép đúng quyền và [ba tệp tham chiếu](EXTERNAL.md#tái-lập-sms), dùng Python 3.11 chạy `python -m dataset_pipeline.reported_sms` trong thư mục làm việc chưa có bản phát hành này. Đối chiếu các mã băm với manifest đã công bố. Đổi trích dẫn, nhãn hoặc quy tắc nhóm sẽ tạo một phép đo khác. Bản clone công khai cho phép rà nguồn, kiểm tra mã và thống kê. Muốn tái lập đúng từng byte cần bản chép riêng và các checkpoint đã xác minh.
