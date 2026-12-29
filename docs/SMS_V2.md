# Đối chiếu che dữ liệu và mô hình SMS v2

## Thiết kế thí nghiệm

Giả thuyết cần kiểm tra là quy tắc che bớt nhầm ranh giới câu và tên đường công cộng, đồng thời giữ nguyên việc che thông tin thật trong các ca hồi quy. Cả hai mô hình dự đoán nhãn gộp **rác hoặc lừa đảo**. Không dùng tập test để quyết định ngưỡng, hệ số C hoặc epoch.

1. Kiểm tra SHA-256 của [nguồn và bản chia v1](DATASET.md). Đọc lại 2.991 tin nguồn theo thứ tự mã dòng. Khôi phục dòng gốc của từng tin được giữ bằng khóa văn bản che theo v1, đối chiếu lại văn bản và nhãn. Không thêm lại những tin đã loại. V1 vẫn dùng `legacy=True`.
2. V2 giữ một số từ mở đầu câu viết hoa ngay sau dấu chấm, khi còn từ tiếp theo. Vẫn che đường dẫn có giao thức, đường dẫn nhiều tầng, ký hiệu chấm bị làm rối và email. Chỉ giữ một số tên công cộng sau “đường” hoặc “phố” khi không thấy số nhà phía trước hoặc trường địa chỉ. Đây là danh sách hẹp trong [mã tiền xử lý](../backend/app/text_preprocessing.py), có thể bỏ sót ngữ cảnh khác. Bộ kiểm thử không chứng minh đã ẩn danh hết. Giữ `colab_allowed=false`.
3. Dùng lại 2.263 dòng với đúng nhãn, mã nhóm và tập của từng dòng. **Chỉ hai tin train** thay đổi, mỗi tin bớt một lần che URL. Validation và test không đổi. Không có văn bản trùng hay cặp gần trùng xuyên tập theo Jaccard trigram ký tự ≥ 0,85 trên mẫu câu dài từ 24 ký tự. Đếm được 505 cặp gần trùng nội bộ. Kiểm tra này có thể bỏ sót cách diễn đạt lại hoàn toàn.
4. Giữ seed 42. Train gồm 1.357 tin trong 1.164 nhóm, validation gồm 452 tin trong 389 nhóm, test gồm 454 tin trong 389 nhóm. Baseline chọn C = 10 từ lưới cũ bằng Macro-F1 validation. PhoBERT-base huấn luyện từ checkpoint gốc trên RTX 4050 Laptop với VnCoreNLP, tối đa 128 token, batch 8, learning rate 0,00002. Macro-F1 validation theo epoch là 92,69%, 94,06% và 94,91%. Chọn epoch 3.

## Đo trên test cố định

| Mô hình | Accuracy | Macro-F1 | Precision dương | Recall dương | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| Baseline v1 | 94,93% | 93,90% | 90,37% | 92,42% | 13 | 10 |
| Baseline v2 | 94,93% | 93,90% | 90,37% | 92,42% | 13 | 10 |
| PhoBERT v1 | 96,92% | 96,28% | 94,03% | 95,45% | 8 | 6 |
| PhoBERT v2 | 96,92% | 96,29% | 93,38% | 96,21% | 9 | 5 |

Số lỗi PhoBERT vẫn là 14. V2 bỏ sót ít hơn một tin và cảnh báo nhầm thêm một tin. Macro-F1 thay đổi khoảng 0,016 điểm phần trăm trên giá trị chưa làm tròn. Một seed và hai mẫu train thay đổi chưa đủ để quy chênh lệch cho quy tắc che, nhất là khi huấn luyện GPU có thể dao động. So sánh này dùng lại test cũ. Cần kiểm tra trên dữ liệu độc lập trước khi suy rộng.

### Đối chiếu bằng trọng số đã lưu

[RECHECK_V2.json](RECHECK_V2.json) tái lập đúng hai ma trận test từ checkpoint. Bootstrap theo nhóm với 10.000 lần lấy mẫu, seed 42, cho khoảng 95% của chênh lệch Macro-F1 **PhoBERT v2 trừ baseline v2** từ −0,51 đến +5,80 điểm phần trăm. Khoảng chứa 0. Phép tính này so sánh hai kiến trúc trong v2, chưa ước lượng tác động riêng của thay đổi tiền xử lý.

Áp dụng lại quy tắc chọn ngưỡng validation đã dùng ở v1. Baseline v2 giữ 0,40 và 0,64. PhoBERT v2 dùng 0,01 và 0,83. Nhóm thấp có 303 tin (6 dương), trung bình 22 (5 dương), cao 127 (121 dương). Mức cao đạt precision 121/127 = 95,28% trên validation. Chọn mức khuyến nghị độc lập với nhãn dùng để tính các chỉ số test.

## Chạy lại cục bộ

Từ gốc repository trong PowerShell, chuẩn bị môi trường theo [baseline](BASELINE_REPORT.md) và [PhoBERT](PHOBERT_REPORT.md). Lệnh tạo dữ liệu và huấn luyện yêu cầu thư mục đích chưa tồn tại. Dùng bản sao làm việc riêng khi tái lập, giữ nguyên các artifact đã công bố. Không ghi đè tệp tin cậy bằng kết quả mới.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:VIETSHIELD_PHOBERT_PYTHON = (Resolve-Path artifacts/.phobert-env/Scripts/python.exe).Path
python -m dataset_pipeline.public_sms_v2 data/external/vietnamese-sms-a90e2bd/full_dataset.csv data/releases/vs-public-sms-v1 data/releases/vs-public-sms-v2
python -m dataset_pipeline.baseline data/releases/vs-public-sms-v2 artifacts/vs-public-sms-v2-baseline
& $env:VIETSHIELD_PHOBERT_PYTHON -m dataset_pipeline.phobert data/releases/vs-public-sms-v2 artifacts/vs-public-sms-v2-baseline/baseline_metrics.json artifacts/vs-public-sms-v2-phobert --checkpoint-dir artifacts/checkpoints/phobert-base-ce23bbd --segmenter-cache artifacts/vncorenlp
python -m dataset_pipeline.snapshot
.\backend\.venv\Scripts\python -m dataset_pipeline.recheck --version v2
```

`snapshot` chỉ in siêu dữ liệu và SHA-256 để đối chiếu với [danh mục v2](../backend/app/releases_v2.json). Nếu byte trọng số khác bản đã xác minh, bộ nạp sẽ từ chối. Không tự thêm mã băm chưa rà soát vào danh mục. Xem [hướng dẫn chuyển mô hình](WORKSPACE.md).
