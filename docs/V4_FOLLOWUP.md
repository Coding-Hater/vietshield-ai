# V4 trên SMS tiếng Việt và ngưỡng cảnh báo tiếng Anh

[Commit khóa trước khi đo trên tiếng Việt](https://github.com/Coding-Hater/vietshield-ai/commit/f39d9c5) · [Mã đo](../dataset_pipeline/v4_followup.py) · [Kết quả Việt](V4_VI.json) · [Ngưỡng Anh](V4_EN_POLICY.json)

## Có nên đổi mặc định cho tiếng Việt?

Giữ v2 làm mặc định. Trên 41 nhóm ngoài nguồn, cả ba phiên bản TF-IDF phát hiện 17/25 tin dương tính. V4 báo nhầm 7/16 tin đối chứng. Tập nhỏ và chọn thủ công nên chưa đủ bằng chứng để kết luận mô hình nào tốt hơn trong dân số.

| Tập đánh giá | TF-IDF | Macro-F1 | Precision | Recall | Báo nhầm | Bỏ sót |
|---|---|---:|---:|---:|---:|---:|
| Ngoài nguồn, 41 nhóm | v2 | 70,29% | 80,95% | 68,00% | 4 | 8 |
| | v3 | 64,83% | 73,91% | 68,00% | 6 | 8 |
| | v4 | 61,97% | 70,83% | 68,00% | 7 | 8 |
| Ham/spam, 712 nhóm | v2 | 14,83% | 7,06% | 61,97% | 579 | 27 |
| | v3 | 85,49% | 79,03% | 69,01% | 13 | 22 |
| | v4 | 89,49% | 88,33% | 74,65% | 7 | 18 |

- [41 nhóm ngoài nguồn](SMS_EXTENSION.md) gồm 21 nhóm ban đầu và 20 nhóm sau hiệu đính R1. Nhãn dương là lừa đảo theo tài liệu công khai. Một số tin chỉ suy ra kênh SMS qua ngữ cảnh. Đây là dữ liệu đã dùng đối chiếu v2 và v3, tách khỏi huấn luyện và validation. Văn bản từng dùng để loại trùng khi dựng tập Anh.
- [712 nhóm xác nhận](ADAPTATION.md) gồm 641 ham và 71 spam, cùng nguồn với một phần train của v3 và v4. Spam gồm cả quảng cáo. Độ phủ đặc trưng v2 thiếu một nhóm, bảng giữ dự đoán theo hệ số chặn để đối chiếu báo cáo gốc. API từ chối vector rỗng. Các trường hợp còn lại đều có đặc trưng.
- So sánh nhị phân tại 0,5, seed 42. Dùng trọng số v2 và v4 đã kiểm tra SHA-256. Dựng lại v3 từ đúng phần train và đối chiếu mã băm hệ số. Các ma trận v2 và v3 trùng báo cáo trước. Không chọn lại cấu hình, không gộp điểm hai nguồn.
- Khoảng bootstrap 95% cho chênh lệch Macro-F1 v4 trừ v3 là [−9,27 đến 0,00] điểm phần trăm trên 41 nhóm và [+1,54 đến +6,79] trên 712 nhóm. So với v2, lần lượt là [−27,35 đến +10,14] và [+69,61 đến +79,34]. Lấy lại mẫu theo lớp 10.000 lần, giữ cặp dự đoán cùng nhóm. Khoảng này không phản ánh sai lệch chọn nguồn hay biến động giữa các seed.

## Ngưỡng tiếng Anh

Chỉ dùng 967 nhóm **validation** [UCI](BILINGUAL.md), gồm 882 ham và 85 spam. Theo [quy tắc đã có](../dataset_pipeline/recheck.py), chọn mốc thấp lớn nhất đến 0,50 giữ ít nhất 95% spam ở mức trung bình hoặc cao. Chọn mốc cao nhỏ nhất từ 0,50 đạt precision ít nhất 95% với tối thiểu 20 nhóm. Bước tìm 0,01. Nhãn nhị phân vẫn giữ mốc 0,50.

| Chính sách | Thấp (ham / spam) | Trung bình | Cao | Recall từ trung bình | Precision mức cao |
|---|---:|---:|---:|---:|---:|
| Kế thừa 0,40 và 0,64 | 874 / 5 | 3 / 8 | 5 / 72 | 94,12% | 93,51% |
| V4 Anh 0,39 và 0,75 | 874 / 4 | 5 / 11 | 3 / 70 | 95,29% | 95,89% |

Thêm một spam được nhắc xác minh. Hai ham và hai spam chuyển từ cao xuống trung bình. Đây là số đo trên dữ liệu dùng chọn ngưỡng và chọn mô hình. Chưa đánh giá độc lập ba mức mới. Không chấm lại test UCI. Điểm mô hình chưa được hiệu chỉnh thành xác suất.

Chọn TF-IDF v4 rồi đặt **Ngôn ngữ tin nhắn** thành **Tiếng Anh (spam)** cho tin gõ hoặc văn bản OCR. API `POST /api/v1/messages/analyze` nhận `language: "en"` với v4, trả `risk_policy` là `v4-en-uci-val-v1`. Điểm dưới 0,39 là thấp, từ 0,75 là cao. Mô hình khác trả 422 nếu yêu cầu tiếng Anh. Khi bỏ qua ngôn ngữ hoặc chọn `vi`, v4 giữ mốc 0,40 và 0,64. Người dùng tự chọn ngôn ngữ, chưa kiểm chứng tin pha trộn.

## Kiểm tra

Chạy `python -m pytest -q dataset_pipeline/tests` để đối chiếu số liệu công khai. Lượt đo đã thực hiện bằng môi trường [nghiên cứu v4](BILINGUAL.md) với các bản phát hành riêng đã khóa, một luồng OpenBLAS và OMP. Chạy `python -m dataset_pipeline.v4_followup en` trước, lưu chính sách rồi chạy `python -m dataset_pipeline.v4_followup vi`. Mỗi lệnh từ chối ghi đè nếu đã có báo cáo tương ứng trong artifacts hoặc docs. Git chỉ chứa số liệu tổng hợp.
