# Đợt mở rộng SMS độc lập · 20 nhóm mới sau hiệu đính

**Chưa đủ bằng chứng để thay v2.** Trên 11 tin lừa đảo và 9 tin đối chứng mới, TF-IDF v3 phát hiện thêm một tin và báo nhầm thêm một tin so với v2. PhoBERT v3 giảm trung bình 3,14 điểm phần trăm Macro-F1, nhưng chiều thay đổi phụ thuộc seed.

[Giao thức](SMS_EXTENSION_PROTOCOL.md) · [Danh mục nguồn và căn cứ nhãn](SMS_EXTENSION_SOURCES.json) · [Hiệu đính danh mục](SMS_EXTENSION_REVIEW.json) · [Kết quả lọc](SMS_EXTENSION_R1_SPLIT.json) · [Khóa](SMS_EXTENSION_R1_LOCK.json) · [Số liệu từng seed](SMS_EXTENSION_R1_RESULTS.json) · [Mã đánh giá](../dataset_pipeline/sms_extension.py)

## Vì sao số nhóm giảm từ 21 xuống 20?

Khi rà sau phép đo ban đầu, phát hiện tiêu đề N06 đã được điền vào trường nhóm. N06 và N07 vì vậy được tính riêng dù ghi chú N07 yêu cầu gộp dạng tin giả báo có tiền. [Hiệu đính R1](SMS_EXTENSION_REVIEW.json) sửa nhóm, tiêu đề N06 và diễn giải N12. Cả 23 bản chép và nhãn được giữ nguyên. Dùng quy tắc băm đã chốt để giữ N06 và loại N07. [Khóa R1](https://github.com/Coding-Hater/vietshield-ai/commit/48c3027f6e35e2601fcd982d6f71e98ff2873a6a) được lưu trước khi tính lại. Đây là hiệu đính **sau khi đã thấy điểm ban đầu** trên cùng nguồn, không phải đợt thử mới.

| Phép đo ban đầu trước hiệu đính | TF-IDF v2 → v3 | PhoBERT v2 → v3 |
|---|---:|---:|
| 21 nhóm đợt hai | 75,97% → 75,29% | 66,18% → 63,26% |
| 42 nhóm cả hai đợt | 70,83% → 65,41% | 67,50% → 69,77% |

Giữ [bản chia ban đầu](SMS_EXTENSION_SPLIT.json), [khóa ban đầu](SMS_EXTENSION_LOCK.json) và [kết quả ban đầu](SMS_EXTENSION_RESULTS.json) để đối chiếu. Tất cả bảng sau dùng R1. Chênh lệch tính từ số chưa làm tròn.

## Mẫu mới gồm những gì?

Tìm kiếm có chủ đích bằng tiếng Việt trong thông báo của tổ chức, hồ sơ công khai và bài tường thuật người nhận. Ưu tiên bằng chứng về hành vi đã diễn ra, tìm cả tin hợp lệ có từ khóa nhạy cảm như phí, tài khoản, cảnh báo. Chẳng hạn, [Techcombank](https://techcombank.com/thong-tin/thong-bao/canh-bao-hien-tuong-lua-dao-qua-tin-nhan-sms-gia-danh-ngan-hang) ghi nhận đợt SMS mạo danh, [MobiFone](https://vnexpress.net/tong-dai-mobifone-bi-mao-danh-2713272.html) bác bỏ tin trúng thưởng, còn [Công an TP.HCM](https://znews.vn/cong-an-gui-tin-nhan-nhac-nguoi-dan-canh-giac-toi-pham-post648586.html) phát cảnh báo thật. Không sinh SMS, không khôi phục phần bị lược. Không truy cập địa chỉ trong tin.

| Lĩnh vực | Lừa đảo theo nguồn | Đối chứng |
|---|---:|---:|
| Tài chính | 4 | 2 |
| Viễn thông | 3 | 1 |
| Mua bán, vận chuyển | 2 | 1 |
| Dịch vụ công, tiện ích | 1 | 3 |
| Sinh hoạt, giáo dục | 1 | 2 |
| **Tổng** | **11** | **9** |

- **Nguồn và kênh.** 23 trích dẫn từ 22 tài liệu qua bước chọn thủ công. Đây là số đã đưa vào lọc trùng. Không thống kê tổng số kết quả tìm kiếm. 9/20 nhóm giữ lại có nguồn ghi rõ SMS. Với 11 nhóm còn lại, kênh được suy từ ngữ cảnh di động, tổng đài hoặc số điện thoại, chưa xác nhận được giao thức. Xác định được năm công bố của 16 nhóm, từ 2006 đến 2026. Năm xuất bản có thể khác năm gửi tin.
- **Nhãn trước dự đoán.** Mức A gồm 6 dương và 6 âm có xác nhận của tổ chức, cơ quan hoặc bên liên quan. Mức B gồm 5 dương và 3 âm có bằng chứng theo tường thuật. Mức này phản ánh nguồn chứng cứ, không đo xác suất nhãn đúng. Chưa có hai người gán nhãn độc lập hoặc nhật ký nhà mạng. Không suy ra tin hợp lệ chỉ vì người nhận chưa mất tiền.
- **Bảo mật.** Bản chép riêng chỉ lấy đoạn được dẫn, có thể gồm bản trích trên chỉ mục tìm kiếm, ảnh hoặc PDF và có thể chịu lỗi nhận dạng hoặc biên tập. Che số, tên riêng, mã đặt chỗ và liên kết trước khi lưu. Áp dụng tiếp cùng xử lý văn bản v2 cho hai mô hình. Không đưa tên báo, chủ đề, nhãn hoặc chú thích vào đặc trưng. Quyền nội dung thuộc nguồn công bố, không có giấy phép chung cho phép phân phối lại. Git chỉ lưu siêu dữ liệu, mã băm và kết quả tổng hợp.
- **Tách nhóm.** Loại trong khâu rà nguồn các vụ cũ đã nhận ra, tin ví dụ, tin không rõ căn cứ và hội thoại ứng dụng. Đối chiếu 2.991 + 5.819 + 401 dòng tham chiếu và cả 36 bản chép đợt đầu, kể cả 15 bản từng loại. Không chấm lại các tập test dùng làm tham chiếu. Không có nhóm trong 23 ứng viên chạm khóa cũ hoặc mâu thuẫn nhãn. Gộp hai biến thể bưu gửi (N03, N04), hai tin giả báo có tiền (N06, N07) và hai cảnh báo mạo danh (N13, N14). Giữ N03, N06 theo thứ tự băm và N13 theo ưu tiên mức A. Khác bài, khác mẫu vẫn có thể cùng thủ đoạn. Bộ lọc không bảo đảm độc lập về ngữ nghĩa hoặc thời gian.

## Kết quả chính trên 20 nhóm mới

Mỗi hàng là trung bình ± độ lệch chuẩn mẫu theo seed 17, 42 và 73. Precision, recall tính cho lớp lừa đảo theo nguồn. Mô hình học nhãn gộp **rác hoặc lừa đảo**. Dùng ngưỡng nhị phân 0,5, không đánh giá ba mức rủi ro trên giao diện. Không có vector TF-IDF rỗng.

| Mô hình | Macro-F1 | Precision | Recall | Accuracy |
|---|---:|---:|---:|---:|
| TF-IDF v2 | 74,94 ± 0,00% | 80,00 ± 0,00% | 72,73 ± 0,00% | 75,00 ± 0,00% |
| TF-IDF v3 | 74,42 ± 0,00% | 75,00 ± 0,00% | 81,82 ± 0,00% | 75,00 ± 0,00% |
| PhoBERT v2 | 64,67 ± 10,03% | 69,72 ± 9,14% | 63,64 ± 15,75% | 65,00 ± 10,00% |
| PhoBERT v3 | 61,53 ± 7,52% | 67,30 ± 5,14% | 57,58 ± 13,89% | 61,67 ± 7,64% |

| Họ | Thay đổi Macro-F1 v3 trừ v2, điểm % | Khoảng bootstrap ghép cặp 95%, điểm % |
|---|---:|---:|
| TF-IDF | −0,51 | −25,70 đến +24,96 |
| PhoBERT | −3,14 | −24,43 đến +17,37 |

Lấy lại có hoàn lại 11 nhóm dương và 9 nhóm âm trong mỗi lượt. Dùng chung chỉ số rút cho hai phiên bản và ba seed, rồi tính trung bình ba chênh lệch. Dùng 10.000 lượt với seed 42. Hai khoảng đều chứa 0. Độ lệch chuẩn theo seed mô tả biến thiên huấn luyện trên cùng 20 tin. Khoảng bootstrap mô tả độ nhạy với mẫu đã chọn và không sửa được thiên lệch nguồn.

### Kiểm tra theo căn cứ nhãn và kênh

Mỗi ô ghi **số phát hiện đúng / số báo nhầm**. Ba cột dùng mẫu số dương và âm khác nhau. Mức A và kênh SMS có giao nhau. Cả hai đều là tập con của đợt mới.

| Mô hình | Seed | Tất cả (11 dương, 9 âm) | Mức A (6 dương, 6 âm) | Ghi rõ SMS (4 dương, 5 âm) |
|---|---|---:|---:|---:|
| TF-IDF v2 | cả ba | 8 / 2 | 5 / 2 | 4 / 2 |
| TF-IDF v3 | cả ba | 9 / 3 | 5 / 1 | 4 / 2 |
| PhoBERT v2 | 17 | 8 / 2 | 3 / 2 | 4 / 2 |
| PhoBERT v3 | 17 | 6 / 3 | 3 / 2 | 4 / 2 |
| PhoBERT v2 | 42 | 5 / 3 | 2 / 2 | 2 / 3 |
| PhoBERT v3 | 42 | 5 / 3 | 2 / 2 | 3 / 2 |
| PhoBERT v2 | 73 | 8 / 4 | 5 / 3 | 4 / 3 |
| PhoBERT v3 | 73 | 8 / 3 | 5 / 2 | 4 / 2 |

Chỉ một tin đã làm recall trên lát cắt ghi rõ SMS đổi 25 điểm phần trăm. Trên mức A, số phát hiện của mỗi họ giữ nguyên giữa v2 và v3 ở từng seed. Chênh lệch tổng số phát hiện ở đợt mới do các tin mức B. Số đếm bằng nhau vẫn có thể ứng với các tin khác nhau.

## Kết quả bổ sung trên cả 41 nhóm

Cộng từng ô ma trận của [đợt đầu](MULTISEED.md) và đợt mới theo đúng họ, phiên bản và seed, rồi tính lại chỉ số trên 25 dương và 16 âm. Không lấy trung bình hai F1. Chỉ 20 nhóm đợt hai là bằng chứng mới.

| Mô hình | Macro-F1 | Precision | Recall | Accuracy |
|---|---:|---:|---:|---:|
| TF-IDF v2 | 70,29 ± 0,00% | 80,95 ± 0,00% | 68,00 ± 0,00% | 70,73 ± 0,00% |
| TF-IDF v3 | 64,83 ± 0,00% | 73,91 ± 0,00% | 68,00 ± 0,00% | 65,85 ± 0,00% |
| PhoBERT v2 | 66,88 ± 3,48% | 77,91 ± 2,98% | 65,33 ± 8,33% | 67,48 ± 3,73% |
| PhoBERT v3 | 69,23 ± 2,50% | 78,81 ± 1,40% | 69,33 ± 6,11% | 69,92 ± 2,82% |

PhoBERT tăng 7,33 điểm phần trăm Macro-F1 ở đợt đầu, giảm 3,14 điểm ở đợt mới và tăng 2,35 điểm khi gộp. TF-IDF phát hiện 17/25 tin ở cả hai phiên bản khi gộp, số báo nhầm tăng từ 4 lên 6 trong 16 đối chứng. Tỷ lệ gian lận trong mẫu có chủ đích không phản ánh hộp thư thực tế. Precision cũng phụ thuộc tỷ lệ đó. Không suy rộng cho toàn bộ thuê bao hay chọn phiên bản từ phép đo này.

Để kiểm tra ngoài thực địa cần một đợt độc lập có sự đồng ý của người nhận, thời điểm và kênh được xác nhận, nhiều hội thoại cá nhân hợp lệ hơn, hai người gán nhãn trước khi mở dự đoán và quy trình giải quyết bất đồng. Không dùng 41 nhóm này để chọn ngưỡng.

## Kiểm chứng

[Giao thức ban đầu](https://github.com/Coding-Hater/vietshield-ai/commit/707eb3f1abd3f426e68cedb5ca134506413756f7) được lưu trước khi chấm. [Commit khóa dữ liệu và mã đo](https://github.com/Coding-Hater/vietshield-ai/commit/6ba2fbf23dcf99df47f4235e0c079ea63f0e1669) bổ sung kiểm tra kênh SMS trước dự đoán. Giữ nguyên [khóa ba seed](MULTISEED_LOCK.json). TF-IDF v2 là cùng một mô hình cố định. TF-IDF v3 được tái dựng từ đúng hai phần train đã chọn và kiểm tra mã băm hệ số. PhoBERT nạp các checkpoint đã khóa, không huấn luyện thêm. Không chọn lại theo test.

Với bản clone công khai, cài `dataset_pipeline/requirements-dev.txt` và chạy `python -m pytest -q dataset_pipeline/tests`. Kiểm tra được mã băm công khai, số nhóm, số liệu từ ma trận và bảng tổng hợp. Để chạy suy luận cần [môi trường, dữ liệu và trọng số riêng của đợt đầu](MULTISEED.md), cả hai bản chép đã che, cùng các tệp nguồn dùng lọc trùng. Tệp mới `data/external/reported-sms-v2/transcripts.json` là ánh xạ mã N01…N23 sang đoạn tin tương ứng. Không đưa tệp này lên Git.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$py = 'artifacts/.phobert-env/Scripts/python.exe'
& $py -m dataset_pipeline.sms_extension prepare --reviewed
if ($LASTEXITCODE) { throw 'prepare' }
& $py -m dataset_pipeline.sms_extension evaluate 095aa0671f1bc4533775d4cca42237cef7f7d873d645c6edc9f222b0ea0ca57b --reviewed
```

Bỏ qua bước đã có đầu ra khớp khóa. Không ghi đè thư mục `data/releases/reported-sms-v2-r1` hoặc tệp `artifacts/reported-sms-v2-r1.json`. Báo cáo công khai ở [SMS_EXTENSION_R1_RESULTS.json](SMS_EXTENSION_R1_RESULTS.json) có SHA-256 của JSON chuẩn hóa là `a3c0d7447f4c39e9eb8e8cc0f3c667b2052eac740aa6305434c087d6a6d7ef7b`. Cần dữ liệu riêng để tái tạo dự đoán và khoảng bootstrap.
