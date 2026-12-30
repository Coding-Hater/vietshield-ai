# Model Card · VietShield SMS v2

Xem thêm [đánh giá ngoài nguồn](EXTERNAL.md#sms). So sánh trong từng nguồn vì nhãn spam và nhãn scam có phạm vi khác nhau.

[Thử nghiệm thích nghi v3](ADAPTATION.md) giữ hai bản v2 làm đối chứng. V3 chỉ chạy ngoại tuyến ở mốc phân loại 0,5. Các ngưỡng cảnh báo dưới đây chỉ áp dụng cho v2.

[Đợt đầu](MULTISEED.md) và [đợt mở rộng sau hiệu đính](SMS_EXTENSION.md) so sánh ba cặp seed trên tổng cộng 41 nhóm tin từ nguồn khác, gồm 25 nhóm lừa đảo và 16 đối chứng theo nguồn. Hai đợt dùng chung lựa chọn mô hình và ngưỡng 0,5. Mẫu nhỏ và khác phân bố ứng dụng, chưa đủ căn cứ chuyển mô hình phục vụ.

**Mục đích.** Hỗ trợ người nhận quyết định có nên xác minh tin nhắn. Không dùng để tự động chặn giao dịch, kết luận hành vi phạm tội hoặc xác thực danh tính.

| Thành phần | Baseline | PhoBERT-base |
|---|---|---|
| Đầu vào sau che v2 | TF-IDF ký tự 3–5 | VnCoreNLP và tối đa 128 token |
| Học | Hồi quy logistic, C = 10 | Fine-tune ba epoch, batch 8, LR 0,00002 |
| Giải thích | Trọng số nhân TF-IDF | Chưa có giải thích cục bộ |
| Mốc cảnh báo validation | 0,40 và 0,64 | 0,01 và 0,83 |
| Macro-F1 test, seed phục vụ 42 | 93,90% | 96,29% |

**Quyết định.** Điểm lớn hơn 0,5 cho lớp gộp. Mốc cảnh báo thấp ưu tiên recall, mốc cao ưu tiên precision. Vùng giữa yêu cầu xác minh. Không diễn giải điểm thành xác suất mất tiền. Xem [chi phí đánh đổi](MVP.md).

**Phạm vi.** [Dữ liệu](DATA_CARD.md) gộp quảng cáo và lừa đảo. Tin dài có thể bị cắt, tin thiếu dấu hay dùng tiếng lóng có thể đổi dự đoán. Chưa đo theo vùng miền, thời gian hay chiến dịch độc lập. Cần kiểm định lại trước khi đổi nguồn.

**Triển khai.** Baseline v2 mặc định khi sẵn sàng. Giữ v1 để đối chiếu. Kiểm tra [mã băm, cấu hình](../backend/app/releases_v2.json) trước khi nạp. Không phân phối trọng số. [Thí nghiệm mở rộng](STUDY.md) · [Báo cáo huấn luyện](SMS_V2.md).
