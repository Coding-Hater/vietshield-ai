# Khi nào nên yêu cầu xác minh?

## Hai cách đọc kết quả v2

Mốc 0,5 trả lời câu hỏi phân loại nhị phân trong [bảng nghiên cứu](STUDY.md). Giao diện còn khuyến nghị xác minh ở mức trung bình. Vì vậy cần đo riêng số lần làm phiền người nhận và số tin rác hoặc lừa đảo bị bỏ qua. Các ngưỡng sau đã chọn trên validation trước khi đo test, seed 42.

| Mô hình và ngưỡng thấp / cao | Thấp | Trung bình | Cao | Precision nếu cảnh báo từ trung bình | Recall tương ứng |
|---|---:|---:|---:|---:|---:|
| TF-IDF 0,40 / 0,64 | 304 / 8 | 14 / 18 | 4 / 106 | 124/142 = 87,32% | 124/132 = 93,94% |
| PhoBERT 0,01 / 0,83 | 302 / 4 | 13 / 4 | 7 / 124 | 128/148 = 86,49% | 128/132 = 96,97% |

Mỗi ô mức độ ghi **hợp lệ / rác hoặc lừa đảo**. Ví dụ, PhoBERT đưa 17 tin vào vùng trung bình, trong đó 13 tin hợp lệ. Nếu chỉ cảnh báo mức cao thì giảm 13 lần báo nhầm nhưng bỏ sót thêm 4 tin dương. Vì vậy giao diện dùng lời nhắc xác minh ở vùng này và không tự chặn tin. Đích recall 95% khi chọn ngưỡng trên validation không bảo đảm đạt trên test, như trường hợp TF-IDF. Điểm chưa hiệu chỉnh.

[JSON theo từng mức](POLICY.json) · [Mã đo](../dataset_pipeline/policy.py). Chạy `python -m dataset_pipeline.policy` từ gốc với [môi trường và trọng số đã xác minh](SETUP.md). Chương trình dừng nếu ma trận tại mốc phân loại khác [đối chứng](RECHECK_V2.json).

## Bỏ dấu ảnh hưởng đến biểu diễn nào?

Giữ Logistic Regression, seed 42, C = 10 và TF-IDF với tần suất log. So sánh từ đơn và cặp từ theo tokenizer mặc định của scikit-learn với cụm 3–5 ký tự. C được chọn trước cho baseline ký tự nên phép so sánh này chưa tối ưu riêng từng cấu hình. Chỉ fit trên 1.357 tin train. Biến thể tăng cường ghép thêm một bản bỏ dấu tự tạo cho mỗi tin train, chia trọng số mỗi bản thành 0,5. Từ vựng và IDF vẫn được học lại trên tập mở rộng.

| Macro-F1 validation | 452 gốc | 240 gốc có thay đổi | Cùng 240 sau biến đổi |
|---|---:|---:|---:|
| Từ 1–2 | 92,33% | 94,26% | 70,08% |
| Ký tự 3–5 | 94,34% | 93,80% | 82,25% |
| Ký tự 3–5 và tăng cường | 93,83% | 93,80% | 93,32% |

Bỏ dấu rồi che định danh lại theo quy trình v2. So sánh hai cột cuối để tránh thay đổi thành phần mẫu. Tăng cường cải thiện 11,07 điểm phần trăm trên các bản biến đổi nhưng giảm 0,51 điểm trên validation gốc so với baseline ký tự. Đây là thử nghiệm thăm dò với nhãn kế thừa. Vẫn giữ nguyên mô hình phục vụ. Cần nguồn SMS không dấu tự nhiên độc lập trước khi quyết định thay đổi.

[JSON validation](ABLATION.json) · [Mã thử nghiệm](../dataset_pipeline/ablation.py). Chạy `python -m dataset_pipeline.ablation` sau khi dựng [dữ liệu v2](SMS_V2.md). Không đánh giá cấu hình mới trên test.
