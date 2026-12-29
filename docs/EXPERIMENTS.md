# Đo độ ổn định trên SMS v2

## Giao thức

Giữ nguyên SHA-256 của v2, chia theo nhóm với seed 42. Mỗi kiến trúc dùng ba seed huấn luyện 17, 42 và 73. Lần 42 là mô hình phục vụ đã công bố. Hai lần còn lại dùng thư mục riêng. Không chọn lại mô hình phục vụ, ngưỡng hay tham số bằng kết quả test.

Baseline dùng TF-IDF ký tự, chọn C trong 0,1 / 1 / 10 theo Macro-F1 validation. Bộ giải L-BFGS không sử dụng khởi tạo ngẫu nhiên như đầu phân loại PhoBERT. Khi thay seed, baseline có thể không đổi. PhoBERT bắt đầu lại từ cùng checkpoint gốc cho mỗi lần, thay khởi tạo đầu phân loại, thứ tự minibatch và dropout. Giữ epoch tốt nhất theo validation trong ba epoch. Độ lệch chuẩn mẫu dùng mẫu số 3 − 1. Số đo này không bao gồm dao động do đổi cách chia tập hay nguồn dữ liệu.

## Phép đo bổ sung ở seed 42

- **Lỗi.** Mỗi mã đại diện một lần dự đoán sai. FP là báo nhầm tin hợp lệ, FN là bỏ sót tin rác hoặc lừa đảo. Dùng tín hiệu văn bản để đặt giả thuyết cho từng nhóm. Không công bố nội dung, mã nguồn dòng, thời điểm hay thông tin cá nhân. Một tin sai ở cả hai mô hình được tính một lần cho mỗi mô hình.
- **Hiệu chỉnh.** Chia điểm thành 10 khoảng đều rộng 0,1, lấy cả điểm 1 ở khoảng cuối. Bỏ qua khoảng trống. ECE là trung bình gia quyền theo số mẫu của chênh lệch tuyệt đối giữa điểm trung bình và tỷ lệ dương từng khoảng. Brier là trung bình bình phương sai số giữa điểm và nhãn 0/1. Giá trị nhỏ hơn tốt hơn. Brier phản ánh cả khả năng phân biệt. Không khớp hàm hiệu chỉnh trên test.
- **Độ bền.** Đây là **dữ liệu tự tạo** từ SMS test đã che, chỉ dùng để kiểm tra độ nhạy. Từng phép biến đổi độc lập gồm bỏ dấu và đổi đ thành d, thay từ theo từ điển teencode cố định, hoặc chèn dấu * sau hai ký tự đầu của từ dài ít nhất năm ký tự. Giữ placeholder rồi che lại. So sánh cặp trước và sau trên cùng tập con có thay đổi, mốc phân loại 0,5. Giả định giữ nguyên nhãn có thể sai khi bỏ dấu làm đổi nghĩa. Không cộng biến thể vào số mẫu thật.

## Chạy lại tại máy

Chuẩn bị bộ v2, VnCoreNLP, checkpoint gốc, báo cáo và môi trường theo [SMS_V2](SMS_V2.md). Thực hiện tại gốc dự án. Thư mục seed mới phải chưa tồn tại. Nếu đã có các báo cáo đúng bản, bỏ qua vòng lặp.

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$py = 'artifacts/.phobert-env/Scripts/python.exe'
foreach ($s in 17,73) {
  python -m dataset_pipeline.baseline data/releases/vs-public-sms-v2 "artifacts/v2-baseline-$s" --training-seed $s
  if ($LASTEXITCODE) { throw 'Baseline' }
  & $py -m dataset_pipeline.phobert data/releases/vs-public-sms-v2 artifacts/vs-public-sms-v2-baseline/baseline_metrics.json "artifacts/v2-phobert-$s" --checkpoint-dir artifacts/checkpoints/phobert-base-ce23bbd --segmenter-cache artifacts/vncorenlp --training-seed $s
  if ($LASTEXITCODE) { throw 'PhoBERT' }
}
& $py -m dataset_pipeline.diagnostics --device cuda
if ($LASTEXITCODE) { throw 'Diagnostics' }
python -m dataset_pipeline.study --device cuda
python -m pytest -q dataset_pipeline/tests
```

Báo cáo baseline seed 42 truyền cho PhoBERT chỉ để đối chiếu cùng bản chia. Lệnh study đọc sáu báo cáo riêng, đối chiếu seed và SHA-256 trước khi xuất bảng số liệu. Tất cả chạy cục bộ.
