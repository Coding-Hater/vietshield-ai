# Giao thức v3 chốt trước khi chạy

**Giả thuyết.** Bổ sung SMS từ một nguồn khác và giữ các mẫu huấn luyện cũ có thể giúp mô hình nhận biết tin ngắn tốt hơn mà vẫn giữ được phần lớn chất lượng trên nguồn gốc. Mục tiêu là kiểm tra thích nghi với nguồn ham/spam. Không suy rộng thành khả năng bắt lừa đảo trên nguồn chưa gặp.

## Hàng rào dữ liệu

- Cố định hai artifact v2 seed 42 và mốc phân loại 0,5. Không dùng 454 tin test v2, 500 đại diện ham/spam đã chấm hoặc bất kỳ mẫu nào của thormia để fit, chọn mô hình hay báo cáo điểm v3.
- Dựng lại đúng 4.060 đại diện của nguồn ham/spam theo [lần đo trước](EXTERNAL.md). Khóa toàn bộ 500 nhóm đã dùng. Chỉ xét 3.560 nhóm còn lại, chưa chấm. Các dữ liệu cũ chỉ tham gia kiểm tra giao nhóm bằng nội dung đã che. Không dùng nhãn test để xếp hạng.
- Nối thêm các thành phần trùng mẫu câu hoặc gần trùng cả sau khi bỏ dấu, với Jaccard trigram ≥ 0,85 cho chuỗi từ 24 ký tự. Loại thành phần chạm dữ liệu cũ và nhóm xung đột nhãn. Giữ một đại diện theo thứ tự băm đã dùng. Không tạo tin mới.
- Chia theo nhóm bằng StratifiedGroupKFold năm phần, seed 42. Fold 0 là tập xác nhận mới, fold 1 là validation mới, ba fold còn lại chỉ dùng để huấn luyện bổ sung. Mỗi phần có tệp và mã băm riêng. Thực hiện cục bộ, không đưa dữ liệu hay trọng số lên Git.
- Nguồn bổ sung là [Vietnamese SMS Spam Detection Dataset v1 của Trần Minh Mẫn](https://www.kaggle.com/datasets/trnminhmn/vietnamese-sms-spam-detection-dataset/versions/1), Open Database License và Database Contents License theo tác giả. Giữ ham là âm và spam là dương. Bỏ nhãn 1 chưa chắc chắn. Nguồn cũ có nhãn gộp rác hoặc lừa đảo. Không biết tỷ lệ dịch, tính đại diện hay mức chính xác của nhãn. Thử nghiệm này thay đổi vai trò của phần chưa chấm, không dùng lại các mẫu đánh giá ngoài đã công bố.

## Ứng viên và lựa chọn

1. Ghép 1.357 tin train gốc với phần train mới. Mỗi tin xuất hiện một lần mỗi epoch. Giữ nguyên cách che v2.
2. TF-IDF ký tự 3–5, sublinear TF và Logistic Regression C = 10, tối đa 1.000 vòng. Fit lại từ đầu trên train ghép. Hai phương án lần lượt là trọng số đều và `class_weight=balanced`.
3. PhoBERT bắt đầu từ checkpoint v2 đã xác minh, tiếp tục huấn luyện toàn bộ tham số tối đa hai epoch trên train ghép. AdamW, LR 0,00001, weight decay 0,01, warmup tuyến tính 10% số bước rồi giảm tuyến tính, batch 8, cắt chuẩn gradient ở 1, tối đa 128 token với VnCoreNLP. Chọn giữa epoch 1 và 2. Seed 42.
4. Chấm riêng từng họ mô hình trên validation v2 và validation mới. Giữ ứng viên khi Macro-F1 validation cũ giảm tối đa 0,02 tuyệt đối so với v2 cùng họ. Tối đa hóa trung bình đều của hai Macro-F1 validation, tính cả v2 làm phương án dự phòng. Nếu hòa, giữ phương án xuất hiện trước theo thứ tự v2 rồi danh sách trên.
5. Lưu cấu hình, điểm validation và lựa chọn vào báo cáo khóa trước khi mở tập xác nhận. Chỉ chạy so sánh cuối giữa v2 và lựa chọn đã khóa cho từng họ. Không sửa tham số, ngưỡng hay checkpoint sau khi xem kết quả. Báo cáo FP, FN, precision, recall, Macro-F1 và khoảng bootstrap ghép cặp 95% cho chênh lệch Macro-F1 trên tập xác nhận mới (10.000 lần, seed 42, một đại diện mỗi nhóm).
6. V3 là thí nghiệm offline. Không chuyển mô hình phục vụ hay tái sử dụng các ngưỡng ba mức rủi ro của v2 cho v3. Tập xác nhận thuộc cùng nguồn với train bổ sung. Một lần chia và một seed chưa đo được độ ổn định trên nguồn mới khác.

## Bổ sung sau khi khóa mô hình, trước khi có điểm xác nhận

Lệnh xác nhận đầu tiên với [lựa chọn đã khóa](V3_SELECTION.json) dừng ở bước kiểm tra đặc trưng TF-IDF v2. Có vector toàn 0. Khi đó chưa tính dự đoán, chưa có điểm xác nhận và chưa sinh báo cáo. [Giao thức ban đầu](https://github.com/Coding-Hater/vietshield-ai/blob/ccccafe/docs/V3_PROTOCOL.md) chưa quy định trường hợp này.

Giữ nguyên các mô hình, ngưỡng, nhóm và cách tính chỉ số. Báo cáo chính trên toàn bộ 712 tin dùng trực tiếp hàm predict của hồi quy logistic. Với vector 0, logit bằng hệ số chặn đã học. Ghi riêng số vector 0 của từng bản. Để phản ánh việc API từ chối tin không có đặc trưng, báo cáo thêm so sánh ghép cặp TF-IDF trên các tin có đặc trưng ở cả hai bản, tương tự quy tắc lọc của lần đo ngoài nguồn. PhoBERT vẫn đo trên đủ 712 tin. Không chọn lại ứng viên dựa trên độ phủ.
