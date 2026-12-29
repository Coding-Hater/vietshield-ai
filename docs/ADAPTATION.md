# Thích nghi với nguồn SMS mới · v3

Báo cáo này giữ nguyên kết quả seed 42 trên nguồn ham/spam. [Nghiên cứu tiếp theo](MULTISEED.md) kiểm tra ba seed trên một mẫu SMS lừa đảo và đối chứng từ tài liệu công khai.

**Kết quả chính.** Sau khi học thêm 2.134 nhóm ham/spam, hai mô hình đều báo nhầm ít hơn trên những nhóm chưa gặp của cùng nguồn. PhoBERT phát hiện thêm 30 tin spam và báo nhầm ít hơn 40 tin. Cả hai mô hình v3 vẫn bỏ sót 22 trong 71 tin spam. Đây là thí nghiệm ngoại tuyến. Ứng dụng vẫn dùng v2.

[Giao thức trước huấn luyện](https://github.com/Coding-Hater/vietshield-ai/blob/ccccafee642d54887ba96bbc331904704e7d6415/docs/V3_PROTOCOL.md) · [Lựa chọn trước khi chấm](https://github.com/Coding-Hater/vietshield-ai/commit/c8ee8560db248f7f8b44cc9521d7ca81b4c9378d) · [Bổ sung về độ phủ](V3_PROTOCOL.md) · [Kết quả gốc](V3_CONFIRMATION.json)

## So sánh trên 712 nhóm xác nhận mới

Cả bốn bộ phân loại dùng cùng 641 ham và 71 spam, seed 42, ngưỡng nhị phân 0,5. FP là cảnh báo nhầm ham. FN là bỏ sót spam. Precision và recall tính cho spam. Macro-F1 là trung bình F1 của từng lớp, cho hai lớp trọng số như nhau dù chỉ khoảng 10% tin mang nhãn dương.

| Bộ phân loại | TN | FP | FN | TP | Precision | Recall | Macro-F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| TF-IDF v2 | 62 | 579 | 27 | 44 | 7,06% | 61,97% | 14,83% |
| **TF-IDF v3 cân bằng** | 628 | 13 | 22 | 49 | 79,03% | 69,01% | **85,49%** |
| PhoBERT v2 | 594 | 47 | 52 | 19 | 28,79% | 26,76% | 60,02% |
| **PhoBERT v3 epoch 2** | 634 | 7 | 22 | 49 | 87,50% | 69,01% | **87,46%** |

| Macro-F1 v3 trừ v2 cùng họ | Chênh lệch, điểm phần trăm | Khoảng bootstrap 95% |
|---|---:|---:|
| TF-IDF | +70,65 | +65,03 đến +75,86 |
| PhoBERT | +27,44 | +21,71 đến +33,24 |

Mỗi lần bootstrap lấy mẫu có hoàn lại 712 nhóm, dùng cùng lượt rút cho v2 và v3. Lặp 10.000 lần với seed 42, lấy phân vị 2,5% và 97,5%. Hai khoảng đều nằm trên 0 trong lần chia này. Chúng không đo biến thiên khi đổi seed huấn luyện hay đổi nguồn. Không dùng kết quả để xếp hạng lựa chọn triển khai giữa hai kiến trúc. Hai bản v3 có cùng số FN, chưa biết có bỏ sót cùng tin hay không.

**Một tin thiếu đặc trưng.** Lần gọi xác nhận đầu dừng trước khi dự đoán do một tin ham cho vector TF-IDF v2 toàn 0. [Quy tắc bổ sung](V3_PROTOCOL.md) được ghi trước khi chạy lại với đúng mã băm lựa chọn. Bảng trên đo bộ phân loại, dùng hệ số chặn đã học cho vector 0. API v2 sẽ từ chối tin đó. TF-IDF v3 có đặc trưng cho đủ 712 tin. Trên 711 tin cùng có đặc trưng, Macro-F1 TF-IDF tăng từ 14,85% lên 85,48%, chênh +70,63 điểm, khoảng 95% từ +65,09 đến +75,81. Không loại tin nào khỏi phép đo PhoBERT.

## Giới hạn khi diễn giải

- Đây là **thích nghi trong cùng nguồn**. Mô hình đã học từ các nhóm khác của cùng bộ ham/spam. Không lấy các số trên trừ cho điểm của [500 nhóm đã chấm trước đây](EXTERNAL.md#sms) và không dùng chúng để kết luận về nguồn chưa thấy.
- Nguồn mới chưa được thẩm định độc lập về cách thu thập, tỷ lệ bản dịch và sai số gán nhãn. Spam có thể là quảng cáo. Không có bằng chứng v3 bắt lừa đảo thực tế tốt hơn.
- Ràng buộc giữ chất lượng nguồn cũ chỉ được kiểm tra trên validation. Chưa đo độ ổn định qua nhiều seed cho v3. Không hiệu chỉnh xác suất, không đổi ba mức cảnh báo hay đưa v3 vào FastAPI.
- Tập xác nhận đã được sử dụng. Để đánh giá bước tiếp, cần khóa một nguồn SMS khác có quyền nghiên cứu, nhãn được thẩm định và mốc thời gian, rồi kiểm tra độc lập khi đã chốt mô hình.

## Cách tách dữ liệu

Thí nghiệm xuất phát từ việc TF-IDF v2 báo nhầm nhiều tin ngắn khi [đổi nguồn](EXTERNAL.md#sms). Mục tiêu là thích nghi với nguồn ham/spam đã biết. Giữ nguyên quy tắc che định danh, không sinh tin nhắn và không đưa dữ liệu, từ điển hoặc trọng số vào Git.

1. Tái dựng 4.060 nhóm hợp lệ từ [Vietnamese SMS Spam Detection Dataset v1 của Trần Minh Mẫn](https://www.kaggle.com/datasets/trnminhmn/vietnamese-sms-spam-detection-dataset/versions/1). Dùng đúng quy tắc chọn đại diện và sắp xếp theo SHA-256 của lần đo v2. Giữ riêng 500 nhóm từng chấm. Nguồn ghi Open Database License và Database Contents License. Bỏ nhãn 1 chưa chắc chắn, giữ ham và spam. Xem [nguồn, quyền sử dụng và cách lọc](EXTERNAL.md#sms).
2. So 3.560 đại diện còn lại với 2.991 tin gốc, 401 tin thormia và 500 đại diện đã chấm. Chỉ dùng nội dung đã che để so trùng. Nối các khóa trùng, mẫu câu trùng và cặp có Jaccard trên tập cụm ba ký tự ≥ 0,85 với mẫu câu từ 24 ký tự, kể cả sau khi bỏ dấu. Loại một đại diện liên hệ dữ liệu cũ và một đại diện dư trong nhóm. Không có xung đột nhãn mới. Cách này chưa loại trừ hoàn toàn diễn đạt lại hoặc các tin cùng chiến dịch.
3. Chia 3.558 nhóm, một tin mỗi nhóm, bằng StratifiedGroupKFold năm phần với seed 42. Fold 0 để xác nhận, fold 1 để chọn mô hình, ba fold khác để huấn luyện. Mỗi tập nằm ở một tệp riêng. Lệnh `develop` chỉ nạp hai tập train và hai tập validation. **Không chấm lại 454 tin test v2, 500 nhóm ham/spam trước đây hay thormia.**

| Tập | Số nhóm | Số tin | Âm | Dương |
|---|---:|---:|---:|---:|
| Train v2 | 1.164 | 1.357 | 962 | 395 |
| Train bổ sung | 2.134 | 2.134 | 1.923 | 211 |
| Validation v2 | 389 | 452 | 320 | 132 |
| Validation mới | 712 | 712 | 641 | 71 |
| Xác nhận mới | 712 | 712 | 641 | 71 |

[Manifest và mã băm](V3_SPLIT.json). Số lượng hai tập mới bằng nhau do phân tầng. Mã băm khác nhau, bước chuẩn bị kiểm tra trực tiếp cả khóa nội dung và nhóm. Nhãn kỹ thuật `scam` ánh xạ sang **rác hoặc lừa đảo** trên nguồn cũ và **spam** trên nguồn mới. Không gộp hai ma trận thành một chỉ số thực địa.

## Chọn mô hình trên validation

Huấn luyện trên 3.491 SMS, trong đó 606 tin mang nhãn dương. TF-IDF học lại từ điển và trọng số hồi quy logistic. Với `balanced`, mỗi lớp nhận tổng trọng số như nhau nên lỗi ở lớp hiếm có ảnh hưởng lớn hơn. PhoBERT tiếp tục học từ checkpoint v2 với tốc độ học 0,00001 trong hai epoch. Mỗi epoch thấy cả hai nguồn để hạn chế quên nguồn cũ.

| Macro-F1 | Validation cũ | Validation mới | Trung bình đều | Quyết định |
|---|---:|---:|---:|---|
| TF-IDF v2 | 94,34% | 17,60% | 55,97% | Đối chứng |
| TF-IDF trọng số đều | 90,55% | 85,10% | 87,83% | Giảm quá 2 điểm trên nguồn cũ |
| **TF-IDF cân bằng** | **93,72%** | **87,98%** | **90,85%** | Chọn |
| PhoBERT v2 | 94,91% | 55,74% | 75,32% | Đối chứng |
| PhoBERT epoch 1 | 95,68% | 81,17% | 88,43% | Trung bình thấp hơn epoch 2 |
| **PhoBERT epoch 2** | **96,48%** | **83,14%** | **89,81%** | Chọn |

Mỗi nguồn có trọng số 50% khi xếp hạng. Chọn riêng theo từng họ, chỉ nhận phương án giảm tối đa 2 điểm phần trăm trên validation cũ. Các phép tính dùng số chưa làm tròn. [Cấu hình, ma trận và SHA-256 checkpoint](V3_SELECTION.json).

**Vì sao TF-IDF bớt báo nhầm?** Trên 641 tin ham của validation mới, độ dài trung vị sau che là 41 ký tự. Tỷ lệ trung vị các cụm 3–5 ký tự phân biệt có trong từ điển train tăng từ 74,07% lên 93,04%. Hệ số chặn đổi từ +0,8795 xuống −1,3883. Khi tổng đóng góp của các cụm gần 0, mô hình cũ thiên về dự đoán dương. Mô hình mới thiên về âm. Báo nhầm giảm từ 566 xuống 7, bỏ sót tăng từ 20 lên 21. Nhiều yếu tố thay đổi đồng thời nên chưa thể quy toàn bộ tác động cho độ phủ. [Đối chiếu trên validation](V3_AUDIT.json).

## Tái lập cục bộ

Cần bản chia và hai artifact [v2 đã xác minh](SMS_V2.md), bộ tách từ VnCoreNLP cùng [ba tệp nguồn đúng phiên bản](EXTERNAL.md#tái-lập-sms). Dùng Python 3.11 với [thư viện PhoBERT](../dataset_pipeline/requirements-phobert.txt) và Java. Nếu không có trọng số khớp [danh mục v2](../backend/app/releases_v2.json), chỉ chạy được kiểm thử logic và báo cáo. Không thay mã băm để ép bộ nạp chấp nhận tệp.

Chạy PowerShell tại gốc repo. Chỉ chạy bước chuẩn bị lần đầu. Khi tái sử dụng đúng bản chia đã có, đối chiếu mã băm tệp manifest. Các lệnh dưới đây giữ số luồng BLAS cố định để tái dựng đúng hệ số tuyến tính trước khi xác nhận.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:PYTHONUTF8 = '1'
$py = 'artifacts/.phobert-env/Scripts/python.exe'
& $py -m dataset_pipeline.adapt_data
if ($LASTEXITCODE) { throw 'prepare' }
$manifest = 'data/releases/vs-sms-adapt-v3/manifest.json'
$split = (Get-FileHash $manifest -Algorithm SHA256).Hash.ToLowerInvariant()
if ($split -ne '1ab0ee97c8a41c15a2d99002d3f952b837745efc277296866422964ac487f2b0') { throw 'split' }
& $py -m dataset_pipeline.adapt develop $split
if ($LASTEXITCODE) { throw 'develop' }
$selection = 'artifacts/sms-adapt-v3/selection.json'
$lock = (Get-FileHash $selection -Algorithm SHA256).Hash.ToLowerInvariant()
& $py -m dataset_pipeline.adapt audit $lock
if ($LASTEXITCODE) { throw 'audit' }
```

Ghi lại mã băm `$lock` và lựa chọn trước khi mở tập xác nhận. Chỉ khi đã khóa, chạy một lần trong cùng phiên PowerShell.

```powershell
& $py -m dataset_pipeline.adapt confirm $lock
```

Chọn đường dẫn chưa tồn tại cho lần huấn luyện mới với `--run artifacts/ten-lan-chay` trên cả ba lệnh `adapt` và đổi đường dẫn `$selection` tương ứng. Chạy lại trên phần cứng khác có thể làm thay đổi trọng số và mã băm. Nếu đã xem điểm xác nhận, mọi phương án tiếp theo cần một tập xác nhận khác.

[Mã chia nhóm](../dataset_pipeline/adapt_data.py) · [Huấn luyện và xác nhận](../dataset_pipeline/adapt.py) · [Kiểm tra báo cáo trên CI](../dataset_pipeline/tests/test_adapt_reports.py)
