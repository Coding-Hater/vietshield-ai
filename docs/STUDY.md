# Thực nghiệm bổ sung · SMS v2

[Thiết kế và lệnh tái lập](EXPERIMENTS.md) · [Số liệu máy đọc](STUDY.json) · [Đối chiếu v1/v2](SMS_V2.md)

## Độ nhạy với khởi tạo

Tất cả lần chạy dùng cùng 1.357 tin train, 452 tin validation và 454 tin test. C và epoch chọn bằng validation. Dòng seed 42 là bản phục vụ.

| Seed | C | Macro-F1 baseline | Epoch | Macro-F1 PhoBERT | Recall PhoBERT |
|---:|---:|---:|---:|---:|---:|
| 17 | 10 | 93,90% | 3 | 96,29% | 96,21% |
| 42 | 10 | 93,90% | 3 | 96,29% | 96,21% |
| 73 | 10 | 93,90% | 3 | 95,53% | 96,21% |

Các ô dưới ghi trung bình ± độ lệch chuẩn mẫu theo đơn vị phần trăm. Precision và recall tính trên nhãn gộp rác hoặc lừa đảo.

| Mô hình | Macro-F1 | Accuracy | Precision | Recall |
|---|---:|---:|---:|---:|
| Baseline | 93,90 ± 0,00% | 94,93 ± 0,00% | 90,37 ± 0,00% | 92,42 ± 0,00% |
| PhoBERT | 96,04 ± 0,44% | 96,70 ± 0,38% | 92,71 ± 1,16% | 96,21 ± 0,00% |

Ba lần chạy chưa đại diện cho biến thiên giữa các nguồn SMS. Baseline dùng L-BFGS trên cùng ma trận đặc trưng. Cần phân biệt độ lệch chuẩn theo seed với [khoảng bootstrap theo nhóm](SMS_V2.md).

## Sai ở đâu trên 454 tin thật?

Bảng ở seed 42 ghi FP / FN. Mỗi tin chỉ vào nhóm đầu tiên khớp theo thứ tự dưới đây. Mã E chỉ đánh số lượt sai trong báo cáo, không trỏ đến dòng dữ liệu. Không thể xác nhận nguyên nhân chỉ từ tín hiệu quan sát.

| Dấu hiệu | Baseline | PhoBERT |
|---|---:|---:|
| Ngôn ngữ quảng cáo | 0 / 4 | 0 / 0 |
| Xác thực hoặc thanh toán | 1 / 0 | 2 / 0 |
| Có liên kết đã che | 3 / 3 | 4 / 3 |
| Tin ngắn, tối đa sáu từ | 1 / 0 | 0 / 0 |
| Còn dấu che khác | 4 / 3 | 3 / 2 |
| Chưa xác định | 4 / 0 | 0 / 0 |

Quảng cáo có thể giống thông báo dịch vụ hợp lệ. Từ về thanh toán hay OTP xuất hiện cả trong cảnh báo chính thức. Khi che liên kết hoặc thông tin riêng, mô hình mất một phần ngữ cảnh. Với tin ngắn, số đặc trưng hữu ích có thể ít. Cần thẩm định thủ công trước khi quy lỗi cho nhãn hoặc cơ chế cụ thể.

<details>
<summary>Danh sách từng lượt sai đã ẩn danh</summary>

| Tín hiệu | Mô hình | Loại | Mã lượt |
|---|---|---|---|
| Ngôn ngữ quảng cáo | Baseline | FN | E01, E02, E03, E04 |
| Xác thực hoặc thanh toán | Baseline | FP | E05 |
| Xác thực hoặc thanh toán | PhoBERT | FP | E06, E07 |
| Có liên kết đã che | Baseline | FN | E08, E09, E10 |
| Có liên kết đã che | Baseline | FP | E11, E12, E13 |
| Có liên kết đã che | PhoBERT | FN | E14, E15, E16 |
| Có liên kết đã che | PhoBERT | FP | E17, E18, E19, E20 |
| Tin ngắn, tối đa sáu từ | Baseline | FP | E21 |
| Còn dấu che khác | Baseline | FN | E22, E23, E24 |
| Còn dấu che khác | Baseline | FP | E25, E26, E27, E28 |
| Còn dấu che khác | PhoBERT | FN | E29, E30 |
| Còn dấu che khác | PhoBERT | FP | E31, E32, E33 |
| Chưa xác định | Baseline | FP | E34, E35, E36, E37 |

</details>

## Điểm có phản ánh đúng tần suất dương?

![Đường tin cậy của hai mô hình](reliability.svg)

Đường chéo thể hiện điểm bằng tỷ lệ dương thực tế. Điểm bên dưới đường chéo cho thấy mô hình ước lượng cao hơn tần suất ghi nhận. ECE / Brier của baseline là **0,0540 / 0,0456**, của PhoBERT là **0,0243 / 0,0285**. Các khoảng ít mẫu có thể dao động mạnh. Đây là phép đo cho lớp gộp. Chưa hiệu chỉnh điểm và không dùng test để khớp hàm hiệu chỉnh.

## Thử độ bền bằng dữ liệu tự tạo

Từng ô ghi Macro-F1 trên cùng nhóm tin gốc → biến thể, trong ngoặc là số lần đổi nhãn. Chỉ so trong từng hàng vì mỗi phép biến đổi có tập con riêng.

| Biến đổi | Tin đổi | Baseline | PhoBERT |
|---|---:|---|---|
| Không dấu | 244 | 93,62% → 83,57% (31) | 98,72% → 83,67% (36) |
| Teencode | 134 | 95,32% → 94,52% (1) | 97,63% → 98,42% (1) |
| Chèn ký tự | 424 | 95,74% → 95,74% (2) | 96,03% → 94,77% (10) |

Bỏ dấu gây sụt Macro-F1 nhiều nhất cho cả hai mô hình. Trong 134 tin teencode, mỗi mô hình chỉ đổi một nhãn. Điểm PhoBERT tăng trong trường hợp này chưa đủ để kết luận teencode có lợi. Các phép sửa tự động có thể làm đổi nghĩa. Không dùng những biến thể này để ước lượng hiệu năng ngoài thực tế.
