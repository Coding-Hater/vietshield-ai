# Thử nghiệm SMS Việt và Anh trên validation

Dừng thu thập cá nhân. Chỉ thêm [SMS Spam Collection, Almeida và Hidalgo, UCI 2011](https://archive.ics.uci.edu/dataset/228/sms+spam+collection), [DOI](https://doi.org/10.24432/C5CC84), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Che định danh, gộp trùng và chia lại theo nhóm. Không phân phối SMS. Nhãn dương tiếng Anh là spam, nhãn gốc tiếng Việt gộp rác và lừa đảo.

- Giữ nguyên train và hai validation tiếng Việt v3. Chỉ dùng kho tham chiếu cũ để lọc trùng, không chấm lại test. Với UCI, chặn khóa văn bản đã che, mẫu bỏ dấu sau bỏ mã che và Jaccard trigram từ 0,65 cho mẫu dài từ 24 ký tự. Loại cả nhóm liên thông chạm nguồn cũ hoặc xung đột. Một đại diện theo băm seed 42, chia nhóm năm fold như v2. Giữ kín fold test.
- So sánh TF-IDF v3 cân bằng với cùng cấu hình học thêm train Anh, sau đó thêm TF-IDF từ 1–2 gram cùng ký tự 3–5 gram và thử LinearSVC C=1 hoặc Logistic Regression C=10, cân bằng lớp. Không tìm ngưỡng. Chọn theo trung bình đều Macro-F1 ba validation, yêu cầu từng validation Việt không giảm quá 2 điểm phần trăm so với v3. Nếu không đạt thì không đề xuất thay thế.
- Báo cáo FP, FN và độ dài tin sau che, không công bố nội dung. Đây là phát triển mô hình, không xác nhận hiệu quả trên test. Giữ nguyên ứng dụng.
