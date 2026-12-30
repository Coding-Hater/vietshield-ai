# Đợt mở rộng SMS độc lập · 21 nhóm mới

**Chưa đủ bằng chứng để thay v2.** Trên 12 tin lừa đảo và 9 tin đối chứng mới, TF-IDF v3 phát hiện thêm một tin và báo nhầm thêm một tin so với v2. PhoBERT v3 giảm trung bình 2,91 điểm phần trăm Macro-F1, nhưng chiều thay đổi phụ thuộc seed. Kết quả trên hai đợt khác nhau đáng kể.

[Giao thức](SMS_EXTENSION_PROTOCOL.md) · [Danh mục nguồn và căn cứ nhãn](SMS_EXTENSION_SOURCES.json) · [Kết quả lọc](SMS_EXTENSION_SPLIT.json) · [Khóa](SMS_EXTENSION_LOCK.json) · [Số liệu từng seed](SMS_EXTENSION_RESULTS.json) · [Mã đánh giá](../dataset_pipeline/sms_extension.py)

## Mẫu mới gồm những gì?

Tìm kiếm có chủ đích bằng tiếng Việt trong thông báo của tổ chức, hồ sơ công khai và bài tường thuật người nhận. Ưu tiên bằng chứng về hành vi đã diễn ra, tìm cả tin hợp lệ có từ khóa nhạy cảm như phí, tài khoản, cảnh báo. Chẳng hạn, [Techcombank](https://techcombank.com/thong-tin/thong-bao/canh-bao-hien-tuong-lua-dao-qua-tin-nhan-sms-gia-danh-ngan-hang) ghi nhận đợt SMS mạo danh, [MobiFone](https://vnexpress.net/tong-dai-mobifone-bi-mao-danh-2713272.html) bác bỏ tin trúng thưởng, còn [Công an TP.HCM](https://znews.vn/cong-an-gui-tin-nhan-nhac-nguoi-dan-canh-giac-toi-pham-post648586.html) phát cảnh báo thật. Không sinh SMS, không khôi phục phần bị lược. Không truy cập địa chỉ trong tin.

| Lĩnh vực | Lừa đảo theo nguồn | Đối chứng |
|---|---:|---:|
| Tài chính | 4 | 2 |
| Viễn thông | 3 | 1 |
| Mua bán, vận chuyển | 3 | 1 |
| Dịch vụ công, tiện ích | 1 | 3 |
| Sinh hoạt, giáo dục | 1 | 2 |
| **Tổng** | **12** | **9** |

- **Nguồn và kênh.** 23 trích dẫn từ 22 tài liệu qua bước chọn thủ công. Đây là số đã đưa vào lọc trùng. Không thống kê tổng số kết quả tìm kiếm. 9/21 nhóm giữ lại có nguồn ghi rõ SMS. Với 12 nhóm còn lại, kênh được suy từ ngữ cảnh di động, tổng đài hoặc số điện thoại, chưa xác nhận được giao thức. Năm bài công bố xác định được cho 16 nhóm, từ 2006 đến 2026. Năm xuất bản có thể khác năm gửi tin.
- **Nhãn trước dự đoán.** Mức A gồm 7 dương và 6 âm có xác nhận của tổ chức, cơ quan hoặc bên liên quan. Mức B gồm 5 dương và 3 âm có bằng chứng theo tường thuật. Mức này phản ánh nguồn chứng cứ, không đo xác suất nhãn đúng. Chưa có hai người gán nhãn độc lập hoặc nhật ký nhà mạng. Không suy ra tin hợp lệ chỉ vì người nhận chưa mất tiền.
- **Bảo mật.** Bản chép riêng chỉ lấy đoạn được dẫn, có thể gồm bản trích trên chỉ mục tìm kiếm, ảnh hoặc PDF và có thể chịu lỗi nhận dạng hoặc biên tập. Che số, tên riêng, mã đặt chỗ và liên kết trước khi lưu. Áp dụng tiếp cùng xử lý văn bản v2 cho hai mô hình. Không đưa tên báo, chủ đề, nhãn hoặc chú thích vào đặc trưng. Quyền nội dung thuộc nguồn công bố, không có giấy phép chung cho phép phân phối lại. Git chỉ lưu siêu dữ liệu, mã băm và kết quả tổng hợp.
- **Tách nhóm.** Loại trong khâu rà nguồn các vụ cũ đã nhận ra, tin ví dụ, tin không rõ căn cứ và hội thoại ứng dụng. Đối chiếu 2.991 + 5.819 + 401 dòng tham chiếu và cả 36 bản chép đợt đầu, kể cả 15 bản từng loại. Không chấm lại các tập test dùng làm tham chiếu. Không có nhóm trong 23 ứng viên chạm khóa cũ hoặc mâu thuẫn nhãn. Gộp hai biến thể bưu gửi (N03, N04) và hai cảnh báo mạo danh (N13, N14). Giữ N03 theo thứ tự băm và N13 theo ưu tiên mức A. Khác bài, khác mẫu vẫn có thể cùng thủ đoạn. Bộ lọc không bảo đảm độc lập về ngữ nghĩa hoặc thời gian.

## Kết quả chính trên 21 nhóm mới

Mỗi hàng là trung bình ± độ lệch chuẩn mẫu theo seed 17, 42 và 73. Precision, recall tính cho lớp lừa đảo theo nguồn. Mô hình học nhãn gộp **rác hoặc lừa đảo**. Dùng ngưỡng nhị phân 0,5, không đánh giá ba mức rủi ro trên giao diện. Không có vector TF-IDF rỗng.

| Mô hình | Macro-F1 | Precision | Recall | Accuracy |
|---|---:|---:|---:|---:|
| TF-IDF v2 | 75,97 ± 0,00% | 81,82 ± 0,00% | 75,00 ± 0,00% | 76,19 ± 0,00% |
| TF-IDF v3 | 75,29 ± 0,00% | 76,92 ± 0,00% | 83,33 ± 0,00% | 76,19 ± 0,00% |
| PhoBERT v2 | 66,18 ± 9,44% | 72,57 ± 8,11% | 66,67 ± 14,43% | 66,67 ± 9,52% |
| PhoBERT v3 | 63,26 ± 6,96% | 70,56 ± 4,19% | 61,11 ± 12,73% | 63,49 ± 7,27% |

| Họ | Thay đổi Macro-F1 v3 trừ v2, điểm % | Khoảng bootstrap ghép cặp 95%, điểm % |
|---|---:|---:|
| TF-IDF | −0,68 | −24,49 đến +23,61 |
| PhoBERT | −2,91 | −24,10 đến +17,11 |

Lấy lại có hoàn lại 12 nhóm dương và 9 nhóm âm trong mỗi lượt. Dùng chung chỉ số rút cho hai phiên bản và ba seed, rồi tính trung bình ba chênh lệch. Dùng 10.000 lượt với seed 42. Hai khoảng đều chứa 0. Độ lệch chuẩn theo seed mô tả biến thiên huấn luyện trên cùng 21 tin. Khoảng bootstrap mô tả độ nhạy với mẫu đã chọn và không sửa được thiên lệch nguồn.

### Kiểm tra theo căn cứ nhãn và kênh

Mỗi ô ghi **số phát hiện đúng / số báo nhầm**. Ba cột dùng mẫu số dương và âm khác nhau. Mức A và kênh SMS có giao nhau. Cả hai đều là tập con của đợt mới.

| Mô hình | Seed | Tất cả (12 dương, 9 âm) | Mức A (7 dương, 6 âm) | Ghi rõ SMS (4 dương, 5 âm) |
|---|---|---:|---:|---:|
| TF-IDF v2 | cả ba | 9 / 2 | 6 / 2 | 4 / 2 |
| TF-IDF v3 | cả ba | 10 / 3 | 6 / 1 | 4 / 2 |
| PhoBERT v2 | 17 | 9 / 2 | 4 / 2 | 4 / 2 |
| PhoBERT v3 | 17 | 7 / 3 | 4 / 2 | 4 / 2 |
| PhoBERT v2 | 42 | 6 / 3 | 3 / 2 | 2 / 3 |
| PhoBERT v3 | 42 | 6 / 3 | 3 / 2 | 3 / 2 |
| PhoBERT v2 | 73 | 9 / 4 | 6 / 3 | 4 / 3 |
| PhoBERT v3 | 73 | 9 / 3 | 6 / 2 | 4 / 2 |

Chỉ một tin đã làm recall trên lát cắt ghi rõ SMS đổi 25 điểm phần trăm. Trên mức A, số phát hiện của mỗi họ giữ nguyên giữa v2 và v3 ở từng seed. Chênh lệch tổng số phát hiện ở đợt mới do các tin mức B. Số đếm bằng nhau vẫn có thể ứng với các tin khác nhau.

## Kết quả bổ sung trên cả 42 nhóm

Cộng từng ô ma trận của [đợt đầu](MULTISEED.md) và đợt mới theo đúng họ, phiên bản và seed, rồi tính lại chỉ số trên 26 dương và 16 âm. Không lấy trung bình hai F1. Chỉ 21 nhóm đợt hai là bằng chứng mới.

| Mô hình | Macro-F1 | Precision | Recall | Accuracy |
|---|---:|---:|---:|---:|
| TF-IDF v2 | 70,83 ± 0,00% | 81,82 ± 0,00% | 69,23 ± 0,00% | 71,43 ± 0,00% |
| TF-IDF v3 | 65,41 ± 0,00% | 75,00 ± 0,00% | 69,23 ± 0,00% | 66,67 ± 0,00% |
| PhoBERT v2 | 67,50 ± 3,37% | 78,92 ± 2,91% | 66,67 ± 8,01% | 68,25 ± 3,64% |
| PhoBERT v3 | 69,77 ± 2,42% | 79,74 ± 1,36% | 70,51 ± 5,88% | 70,63 ± 2,75% |

PhoBERT tăng 7,33 điểm phần trăm Macro-F1 ở đợt đầu, giảm 2,91 điểm ở đợt mới và tăng 2,27 điểm khi gộp. TF-IDF phát hiện 18/26 tin ở cả hai phiên bản khi gộp, số báo nhầm tăng từ 4 lên 6 trong 16 đối chứng. Tỷ lệ gian lận trong mẫu có chủ đích không phản ánh hộp thư thực tế. Precision cũng phụ thuộc tỷ lệ đó. Không suy rộng cho toàn bộ thuê bao hay chọn phiên bản từ phép đo này.

Để kiểm tra ngoài thực địa cần một đợt độc lập có sự đồng ý của người nhận, thời điểm và kênh được xác nhận, nhiều hội thoại cá nhân hợp lệ hơn, hai người gán nhãn trước khi mở dự đoán và quy trình giải quyết bất đồng. Không dùng 42 nhóm này để chọn ngưỡng.

## Kiểm chứng

[Giao thức ban đầu](https://github.com/Coding-Hater/vietshield-ai/commit/707eb3f1abd3f426e68cedb5ca134506413756f7) được lưu trước khi chấm. [Commit khóa dữ liệu và mã đo](https://github.com/Coding-Hater/vietshield-ai/commit/6ba2fbf23dcf99df47f4235e0c079ea63f0e1669) bổ sung kiểm tra kênh SMS trước dự đoán. Giữ nguyên [khóa ba seed](MULTISEED_LOCK.json). TF-IDF v2 là cùng một mô hình cố định. TF-IDF v3 được tái dựng từ đúng hai phần train đã chọn và kiểm tra mã băm hệ số. PhoBERT nạp các checkpoint đã khóa, không huấn luyện thêm. Không chọn lại theo test.

Với bản clone công khai, cài `dataset_pipeline/requirements-dev.txt` và chạy `python -m pytest -q dataset_pipeline/tests`. Kiểm tra được mã băm công khai, số nhóm, số liệu từ ma trận và bảng tổng hợp. Để chạy suy luận cần [môi trường, dữ liệu và trọng số riêng của đợt đầu](MULTISEED.md), cả hai bản chép đã che, cùng các tệp nguồn dùng lọc trùng. Tệp mới `data/external/reported-sms-v2/transcripts.json` là ánh xạ mã N01…N23 sang đoạn tin tương ứng. Không đưa tệp này lên Git.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$py = 'artifacts/.phobert-env/Scripts/python.exe'
& $py -m dataset_pipeline.sms_extension prepare
if ($LASTEXITCODE) { throw 'prepare' }
& $py -m dataset_pipeline.sms_extension evaluate db36b2d07fd6dcdb921d481aabf34ccb5db6c906db9dd7c73f828d8d3d933537
```

Bỏ qua bước đã có đầu ra khớp khóa. Không ghi đè thư mục `data/releases/reported-sms-v2` hoặc tệp `artifacts/reported-sms-v2.json`. Báo cáo công khai ở [SMS_EXTENSION_RESULTS.json](SMS_EXTENSION_RESULTS.json) có SHA-256 của JSON chuẩn hóa là `7e56e2033641b977ed48dc6f88c71b26d2b1fc31cef76a74dacb67e9a20dc4ae`. Cần dữ liệu riêng để tái tạo dự đoán và khoảng bootstrap.
