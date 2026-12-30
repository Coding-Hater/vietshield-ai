# SMS lừa đảo từ nguồn khác · v2 và v3 qua ba seed

Đây là đợt đầu. Xem [21 nhóm mới và kết quả gộp 42 nhóm](SMS_EXTENSION.md) với cùng cấu hình.

**PhoBERT v3 phát hiện 11 trong 14 tin được nguồn xác định là lừa đảo ở cả ba seed.** PhoBERT v2 phát hiện 9, 9 và 10 tin. Số báo nhầm không đổi trong từng cặp. TF-IDF v3 bỏ sót thêm một tin và báo nhầm thêm một tin so với v2. Tín hiệu cải thiện trên nguồn ham/spam không đồng đều khi chuyển sang tin lừa đảo.

[Kết quả JSON](MULTISEED_RESULTS.json) · [Mã đánh giá](../dataset_pipeline/multiseed.py) · [36 trích dẫn và cách chọn 21 nhóm](REPORTED_SMS.md) · [Khóa dữ liệu và mô hình](MULTISEED_LOCK.json)

## Kết quả trên 21 nhóm độc lập với tập phát triển

Mỗi hàng là trung bình ± độ lệch chuẩn mẫu theo seed 17, 42 và 73. Lớp dương là lừa đảo theo tài liệu nguồn. Mẫu gồm 14 tin dương, 7 tin âm. Không có tin nào cho vector TF-IDF rỗng. Không nhân kích thước mẫu lên ba lần.

| Mô hình | Macro-F1 | Precision | Recall | Accuracy |
|---|---:|---:|---:|---:|
| TF-IDF v2 | 65,41 ± 0,00% | 81,82 ± 0,00% | 64,29 ± 0,00% | 66,67 ± 0,00% |
| TF-IDF v3 | 55,53 ± 0,00% | 72,73 ± 0,00% | 57,14 ± 0,00% | 57,14 ± 0,00% |
| PhoBERT v2 | 68,65 ± 2,86% | 85,05 ± 4,35% | 66,67 ± 4,12% | 69,84 ± 2,75% |
| PhoBERT v3 | 75,99 ± 3,31% | 86,97 ± 4,07% | 78,57 ± 0,00% | 77,78 ± 2,75% |

| Chênh lệch Macro-F1 v3 trừ v2 | Trung bình ± độ lệch chuẩn, điểm phần trăm | Khoảng bootstrap 95%, điểm phần trăm |
|---|---:|---:|
| TF-IDF | −9,88 ± 0,00 | −37,59 đến +16,84 |
| PhoBERT | +7,33 ± 2,58 | −5,55 đến +21,68 |

Chênh lệch tính từ chỉ số chưa làm tròn. Độ lệch chuẩn mô tả biến thiên khi đổi seed với các SMS cố định. Khoảng bootstrap mô tả độ nhạy khi lấy mẫu lại nhóm SMS với các mô hình cố định. Mỗi lần rút 14 nhóm dương và 7 nhóm âm có hoàn lại, dùng cùng chỉ số cho mọi cặp rồi tính trung bình chênh lệch. Lấy phân vị 2,5% và 97,5% sau 10.000 lần, seed 42.

**Cả hai khoảng đều chứa 0.** Một tin đối chứng làm tỷ lệ báo nhầm đổi 14,29 điểm phần trăm. Mẫu thuận tiện này có tỷ lệ lừa đảo cao, thiên về các vụ được đưa tin và nhóm đối chứng do tổ chức gửi. Không thể suy ra precision thực địa hay kết luận chắc chắn v3 tốt hơn hoặc kém hơn cho người dùng. Không dùng kết quả này để chọn seed, đổi ngưỡng hoặc chuyển phiên bản phục vụ.

### Số lỗi theo từng cặp

Các cột ma trận lần lượt là số tin âm nhận đúng (TN), báo nhầm (FP), bỏ sót (FN), phát hiện đúng (TP).

| Họ | Seed | v2 TN / FP / FN / TP | v3 TN / FP / FN / TP | Macro-F1 v2 | Macro-F1 v3 |
|---|---|---|---|---:|---:|
| TF-IDF | 17, 42, 73 | 5 / 2 / 5 / 9 | 4 / 3 / 6 / 8 | 65,41% | 55,53% |
| PhoBERT | 17 | 5 / 2 / 5 / 9 | 5 / 2 / 3 / 11 | 65,41% | 74,07% |
| PhoBERT | 42 | 6 / 1 / 5 / 9 | 6 / 1 / 3 / 11 | 70,83% | 79,81% |
| PhoBERT | 73 | 5 / 2 / 4 / 10 | 5 / 2 / 3 / 11 | 69,71% | 74,07% |

Cùng số lần bỏ sót chưa cho biết các phiên bản bỏ sót cùng tin. Chỉ báo cáo tổng theo lớp. Không công bố nội dung SMS hoặc dự đoán gắn với từng trích dẫn.

## Thí nghiệm được khóa như thế nào?

[Quy tắc nhiều seed](MULTISEED_PROTOCOL.md) được lưu trong commit `31e39c6` trước hai lượt huấn luyện bổ sung. [Danh mục và cách lọc SMS](REPORTED_SMS.md) ở `5a94ed4`. [Khóa đánh giá](MULTISEED_LOCK.json) ở [commit 4da90b7](https://github.com/Coding-Hater/vietshield-ai/commit/4da90b7df6e2efaee646bc81bec622a903bedc8d) trước khi tính dự đoán.

- **Huấn luyện.** Giữ bản chia theo nhóm seed 42, 1.357 tin train cũ và 2.134 tin train bổ sung. Chạy thêm seed 17 và 73 trên RTX 4050 Laptop GPU. Tái sử dụng lần 42 đã khóa. Mỗi PhoBERT v3 học tiếp từ phiên bản v2 cùng seed với cùng tokenizer, VnCoreNLP, tối đa 128 token, AdamW, LR 0,00001, batch 8 và bfloat16. Không chấm lại test 454 tin, tập 500 tin ham/spam, thormia hay 712 nhóm xác nhận trước.
- **Chọn mô hình.** Xếp hạng riêng theo họ và seed trên trung bình Macro-F1 của validation cũ và mới, cho phép giảm tối đa 2 điểm phần trăm ở validation cũ. Tất cả chọn PhoBERT epoch 2 và TF-IDF cân bằng lớp. [Seed 17](V3_SELECTION_17.json) · [Seed 42](V3_SELECTION.json) · [Seed 73](V3_SELECTION_73.json).
- **Đối chứng.** TF-IDF v2 dùng cùng một artifact cố định. TF-IDF v3 được fit lại ở mỗi seed, cùng mã băm từ điển, IDF và hệ số. Bộ giải L-BFGS không phụ thuộc vào thứ tự minibatch. Độ lệch chuẩn bằng 0 của baseline không chứng minh nó ổn định khi thay dữ liệu. PhoBERT thay cả checkpoint v2 khởi đầu, dropout và thứ tự minibatch.
- **Đánh giá.** Áp dụng cùng cách che v2, cùng tin và mốc nhị phân 0,5. Nhãn huấn luyện gộp rác hoặc lừa đảo, còn nhãn dương trong mẫu mới là lừa đảo theo nguồn. Điểm đo mức độ chuyển giao giữa hai cách định nghĩa nhãn. Không đánh giá ba mức cảnh báo của giao diện.

### Macro-F1 dùng để lựa chọn

| Họ | Validation cũ, v2 | Validation cũ, v3 | Validation ham/spam, v2 | Validation ham/spam, v3 |
|---|---:|---:|---:|---:|
| TF-IDF | 94,34 ± 0,00% | 93,72 ± 0,00% | 17,60 ± 0,00% | 87,98 ± 0,00% |
| PhoBERT | 95,01 ± 0,41% | 95,56 ± 0,81% | 57,09 ± 1,18% | 81,97 ± 1,15% |

Hai validation đã tham gia chọn ứng viên. Không coi điểm ở bảng này là ước lượng độc lập. Kết quả trên [tập xác nhận ham/spam trước đây](ADAPTATION.md) dành riêng cho seed 42.

## Cách tái lập

Từ gốc repo, chuẩn bị đúng [môi trường và bản chia v3](ADAPTATION.md#tái-lập-cục-bộ), [checkpoint v2 seed 17 và 73](EXPERIMENTS.md), v2 và v3 seed 42 đã xác minh cùng [bản chép riêng](REPORTED_SMS.md). Bộ nạp xác minh tệp trọng số, cấu hình và tokenizer của v2. Các lần chạy mới không ghi đè thư mục đã có.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$py = 'artifacts/.phobert-env/Scripts/python.exe'
$split = '1ab0ee97c8a41c15a2d99002d3f952b837745efc277296866422964ac487f2b0'
foreach ($seed in 17,73) {
    & $py -m dataset_pipeline.adapt develop $split --seed $seed
    if ($LASTEXITCODE) { throw 'develop' }
}
& $py -m dataset_pipeline.reported_sms
if ($LASTEXITCODE) { throw 'prepare' }
```

Bỏ qua các bước đã có đầu ra đã xác minh. Với phép đo công bố, dùng bản khóa trong Git. Lệnh dưới đây chỉ chạy khi mã băm của dữ liệu, bản lựa chọn và trọng số đều khớp. Nếu đã có kết quả cục bộ, chỉ kiểm tra tệp và báo cáo, không chấm lại.

```powershell
& $py -m dataset_pipeline.multiseed evaluate 134915d007173b31689a43dfb802ebb9c0cc7a43baa8a0f251ea4004d3700f4e
```

Lệnh `python -m dataset_pipeline.multiseed lock` dùng khi thiết lập nghiên cứu mới, yêu cầu các tệp lựa chọn công khai khớp bản cục bộ và chưa có tệp khóa. Khi tái huấn luyện trên thiết bị khác, kết quả có thể không khớp từng byte. Không thay mã băm để coi một lần khác là lần đã công bố.

Trên bản clone không có dữ liệu, chạy `python -m pip install -r dataset_pipeline/requirements-dev.txt` rồi `python -m pytest -q dataset_pipeline/tests`. CI tính lại các chỉ số từ ma trận, kiểm tra ba lựa chọn, liên kết mã băm và hai README. Muốn tái lập dự đoán và khoảng bootstrap cần bản chép và các mô hình riêng. Không có bản chép công khai để tránh phân phối lại nội dung tin.
