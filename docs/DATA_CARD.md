# Data Card · vs-public-sms-v2

[Thử nghiệm v4](BILINGUAL.md) bổ sung SMS Spam Collection của UCI theo CC BY 4.0 cho nhánh song ngữ, tách biệt với bản chia Việt. Thu thập cá nhân đã dừng.

Các [nguồn đánh giá bổ sung](EXTERNAL.md#sms) được xử lý riêng, không bổ sung vào tập huấn luyện, validation hay test v2.

[SMS tự nguyện](FIELD_SMS.md) có quy trình thu thập tại máy, duyệt riêng tư, hai lượt nhãn độc lập, kiểm tra bằng chứng và rút lại. Chưa thu thập mẫu thực địa qua quy trình này. Không gộp với các mẫu trích từ báo chí. Chỉ có quyền đánh giá tại máy, không huấn luyện hay chuyển lên Colab.

[Bản chia v3](ADAPTATION.md) giữ nguyên v2 và bổ sung 3.558 nhóm ham/spam chưa chấm. Trong đó 2.134 nhóm dùng để học, 712 để chọn ứng viên và 712 để xác nhận. Dữ liệu bổ sung có nhãn và điều kiện sử dụng riêng.

[reported-sms-v1](REPORTED_SMS.md) là tập đánh giá riêng gồm 14 tin lừa đảo theo nguồn và 7 tin đối chứng sau lọc. Không dùng mẫu này để huấn luyện hoặc chọn tham số. Bản chép từ nguồn công khai có thể đã được biên tập. Không có thẩm định độc lập của hai người.

[Đợt mở rộng reported-sms-v2-r1](SMS_EXTENSION.md) bổ sung 11 nhóm lừa đảo và 9 nhóm đối chứng, sau khi đối chiếu cả 36 bản chép đợt đầu. Trong 20 nhóm mới, 9 nhóm được nguồn ghi rõ là SMS. Còn lại là tin trong ngữ cảnh thuê bao di động, số điện thoại hoặc tổng đài. Đọc [danh mục](SMS_EXTENSION_SOURCES.json) cùng [hiệu đính sau lần chấm đầu](SMS_EXTENSION_REVIEW.json) để xem căn cứ từng nhãn và cách gộp hai tin giả báo có tiền. Chỉ dùng để đánh giá. Số phiên bản tập đánh giá độc lập với số phiên bản mô hình.

**Nguồn.** [Vietnamese SMS Dataset, revision a90e2bd](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset/tree/a90e2bd), tệp full_dataset.csv, 2.991 dòng. Tran Nguyen Thai Tuan, Le Hoang Khang, Nguyen Minh Tai, Nguyen Van Thang và Mai Hoang Dinh. Nguồn công bố giấy phép CC BY 4.0. Xem [đối chiếu SHA-256 và loại mẫu](BASELINE_REPORT.md).

**Nhãn.** 0 là hợp lệ. 1 gộp rác hoặc lừa đảo, kể cả quảng cáo. Kế thừa nhãn nguồn, chưa có hai người thẩm định độc lập. Không đủ nhãn để đánh giá riêng lừa đảo.

| Tập | Hợp lệ | Rác hoặc lừa đảo | Nhóm |
|---|---:|---:|---:|
| Train | 962 | 395 | 1.164 |
| Validation | 320 | 132 | 389 |
| Test | 322 | 132 | 389 |

**Biến đổi.** Chuẩn hóa, che định danh, loại trùng và nhãn mâu thuẫn theo quy trình v1. Chia theo nhóm mẫu câu, seed 42. V2 điều chỉnh cách nhận biết ranh giới câu và tên đường, thay đổi hai tin train. Không đổi nhãn hay thành viên các tập. Xem [quy trình v2](SMS_V2.md).

**Quyền riêng tư và thiên lệch.** Không đưa SMS, CSV hay mã dòng lên Git. Chưa rà thủ công toàn bộ định danh còn sót, giữ `colab_allowed=false`. Nhóm gần trùng không bảo đảm tách được mọi chiến dịch. Chưa xác minh mức đại diện cho dân số Việt Nam. [Quy trình bổ sung nguồn và gán nhãn](DATASET.md).
