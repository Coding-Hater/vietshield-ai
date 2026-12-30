# Biên bản kiểm chứng VietShield AI

Các kết quả dưới đây ghi nhận từng thời điểm. [GitHub Actions trên main](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml?query=branch%3Amain) cho biết trạng thái hiện tại. Các job CI dùng bản clone không có trọng số. Đối chiếu dự đoán và phép đo ngoài nguồn cần dữ liệu và mô hình tại máy.

## Demo 1.0.0 trên Windows

| Phạm vi | Kiểm tra cục bộ | Kết quả |
| --- | --- | --- |
| Dữ liệu và khởi động | `python -m pytest -q dataset_pipeline/tests` | 134 đạt |
| API | Pytest, PostgreSQL 18 tạm, Alembic, PaddleOCR, PhoBERT và v4 | 78 đạt, 2 cảnh báo |
| React | `npm test` và `npm run build` trong frontend | 20 đạt, TypeScript và Vite thành công |
| Bản ngoại tuyến | `python demo.py --check`, Chrome nối API ở cổng 18080 | CSV, giao diện, FastAPI và TF-IDF v2 đạt |
| Bố cục sau chỉnh sửa | Trang đầu, cảnh báo SMS và URL dạng IP ở 320, 390 và 1.360 px | 9 trường hợp không tràn ngang, không có yêu cầu ra ngoài từ trang |

Tại `1a56c11`, chạy `python demo.py --download` trên bản clone sạch cùng máy. Chrome thực hiện 31 vòng SMS và URL trong 900 giây, xen kẽ chiều rộng 390 và 1.360 px. Lần chạy dài dùng giao diện trước khi chỉnh bố cục. Chưa chạy 15 phút trên máy thứ hai. Docker Desktop cục bộ không có daemon sẵn sàng, xem job Compose trên Actions.

Video 135 giây ghi trên Chrome với PostgreSQL tạm. Đã kiểm tra SMS v2, URL, OCR, chuyển PhoBERT, thống kê giảm từ 4 xuống 3 sau khi xóa, chọn v4 tiếng Anh và chuyển về v2. Trang không gửi yêu cầu ra ngoài máy trong lần ghi.

Ví dụ giao diện tự soạn chỉ dùng để kiểm tra thao tác. Một tin hẹn gặp ở thư viện nhận cảnh báo cao từ TF-IDF v2 dù nội dung lành tính. OCR trên ảnh tiêu đề đọc “nhắn” thành “nhăn”. Các quan sát này không tham gia huấn luyện, chọn ngưỡng hoặc tính điểm nghiên cứu.

## Mốc đối chứng v1

Đã chạy cục bộ trên Windows, mã gốc `4353907`, Python 3.11, PostgreSQL 18 tạm, có PaddleOCR và PhoBERT. Đây là kết quả trước khi sửa ở giai đoạn 1.

| Hạng mục | Kết quả |
|---|---|
| Pytest dữ liệu | 18 đạt |
| Pytest backend, gồm PostgreSQL, chuyển mô hình và OCR thật | 40 đạt |
| Alembic trên database mới | upgrade head, downgrade base, upgrade head và check đều đạt |
| Vitest và build | 13 đạt, TypeScript và Vite thành công |
| `backend/check_demo.py` | 7/7 đạt |
| Chrome với bản build, FastAPI và PostgreSQL | Đã thử SMS, lịch sử, xóa, thống kê, chuyển sang PhoBERT và quay lại baseline |
| Docker Compose | `config --quiet` đạt cả khi bật và tắt OCR. Build và chạy container **chưa chạy** vì không kết nối được named pipe của Docker Engine |
| GitHub Actions | **Chưa chạy** cho các thay đổi cục bộ |

### Đối chiếu trọng số

[RECHECK.json](RECHECK.json) là stdout JSON của [recheck.py](../dataset_pipeline/recheck.py) cho v1. Hai lần đối chiếu ban đầu cho cùng kết quả. Lần chạy sau khi mở rộng script bổ sung số tin ở mức trung bình có nhãn kỹ thuật `legitimate` và giữ nguyên toàn bộ trường cũ. Đã kiểm tra SHA-256 của CSV, các tệp mô hình và bộ tách từ. Ma trận trên 454 mẫu test khớp báo cáo huấn luyện. Nhãn dương gộp **rác hoặc lừa đảo**.

| Mô hình v1 | TN / FP / FN / TP | Accuracy | Macro-F1 |
|---|---|---:|---:|
| TF-IDF + Logistic Regression | 309 / 13 / 10 / 122 | 94,93% | 93,90% |
| PhoBERT-base | 314 / 8 / 6 / 126 | 96,92% | 96,28% |

Hàng của ma trận là nhãn thật, cột là dự đoán, thứ tự hợp lệ rồi rác hoặc lừa đảo. `paired_correctness` lần lượt đếm cả hai sai, chỉ PhoBERT đúng, chỉ baseline đúng, cả hai đúng. Khoảng bootstrap 95% cho chênh lệch Macro-F1 (PhoBERT trừ baseline) là **−0,58 đến +5,80 điểm phần trăm**. Lấy lại mẫu 10.000 lần theo nhóm, seed 42, giữ cặp dự đoán trên từng SMS. Khoảng chứa 0 nên chưa thể khẳng định ưu thế ổn định.

## Kiểm chứng sau sửa ở giai đoạn 1

Đã tái tạo dữ liệu v2 từ nguồn gốc, huấn luyện lại cả hai mô hình và chạy [đối chiếu v2](RECHECK_V2.json). Xem [thiết kế so sánh](SMS_V2.md) và [phân tích ngưỡng validation](MVP.md). Hai tệp JSON công bố khớp đầu ra của hai lần chạy với `--version v1` và `--version v2`. Mỗi cặp đếm trong `validation` ghi tổng số tin rồi số tin dương theo nhãn nguồn.

| Hạng mục | Kết quả cục bộ |
|---|---|
| Kiểm thử dữ liệu và báo cáo | 39 đạt, có đối chiếu dữ liệu và trọng số v2 thật |
| Pytest backend | 68 đạt, không bỏ qua ca nào. Hai cảnh báo từ thư viện về OpenTelemetry sắp ngừng hỗ trợ một module và thiếu ccache trong Paddle |
| PostgreSQL 18 tạm và Alembic | Nâng lên 0003, hạ về base rồi nâng lại. Không có thay đổi lược đồ còn thiếu. Kiểm thử chuyển bốn mô hình và lưu đúng mã ngưỡng đạt |
| Vitest và build | 16 đạt, TypeScript và Vite thành công |
| `backend/check_demo.py` | 9/9 đạt gồm FastAPI, PostgreSQL, danh mục, URL, baseline v1 và v2, PhoBERT v1 và v2, PaddleOCR |
| Chrome, bản build với API và PostgreSQL tạm | Đạt trên cửa sổ 390 px và 1.300 px. Đã kiểm tra SMS, chi tiết điểm, lưu lịch sử, bốn ca URL, danh mục bốn mô hình và chuyển từ baseline v2 về v1. Không ghi nhận yêu cầu của trang ra ngoài loopback |
| Liên kết nội bộ | Không phát hiện đường dẫn hỏng trong README và 13 tài liệu Markdown của docs |
| Docker Compose | `config --quiet` đạt với cả hai giá trị INSTALL_OCR. Build và chạy container **chưa chạy** vì thiếu pipe `dockerDesktopLinuxEngine` |
| GitHub Actions | **Chưa chạy** do các commit chỉ ở máy cục bộ |

## Thí nghiệm và báo cáo sau giai đoạn 2–3

- 42 kiểm thử dữ liệu đạt, gồm 39 ca trước và 3 ca mới về hiệu chỉnh, biến thể tự tạo và kiểm tra báo cáo đã công bố.
- [Sáu lượt huấn luyện](STUDY.md) gồm hai mô hình v2 ở ba seed. Chạy lại chẩn đoán riêng trên CPU và GPU với checkpoint seed 42. Hai thiết bị cho cùng nhóm lỗi, số lần đổi nhãn và chỉ số phân loại trên từng biến thể. ECE và Brier sai khác dưới 0,000001. [STUDY.json](STUDY.json) ghi kết quả GPU. Lần thử GPU khi đang huấn luyện song song gặp lỗi cấp phát bộ nhớ. Khi tái lập hãy chạy lần lượt theo [quy trình](EXPERIMENTS.md).
- [Báo cáo nguồn](THESIS.md) giữ mốc v1 cho chương 2–6 và bổ sung kết quả v2 tại chương 8–9. Đã xuất lại Word và PDF 11 trang, kiểm tra bố cục và đối chiếu các số thập phân của Markdown trong cả hai tệp.
- Các giai đoạn này không đổi mã ứng dụng. Kết quả 68 ca backend, 16 ca frontend và 9 bước demo ở trên thuộc giai đoạn 1.

## Tái lập

Chạy từ gốc repo sau khi chuẩn bị môi trường theo [README](../README.md), [PhoBERT](PHOBERT_REPORT.md) và [OCR](URL_OCR.md). Dữ liệu và trọng số nằm ngoài Git. Cần đúng bản phát hành, cả hai báo cáo metrics và các tệp khớp [snapshot v1](../backend/app/releases_v1.json). Nếu thiếu tệp, dừng đối chiếu và giữ nguyên biên bản đã công bố.

```powershell
$env:VIETSHIELD_PHOBERT_PYTHON = (Resolve-Path artifacts/.phobert-env/Scripts/python.exe).Path
.\backend\.venv\Scripts\python -m dataset_pipeline.recheck --version v1
# Đối chiếu thêm v2 và kiểm tra đủ bốn mô hình cần cả hai bộ artifact.
.\backend\.venv\Scripts\python -m dataset_pipeline.recheck --version v2
python -m pytest -q dataset_pipeline/tests
cd frontend
npm test
npm run build
cd ../backend
# Chỉ trỏ POSTGRES_* vào một database kiểm thử riêng đã tạo sẵn.
$env:RUN_POSTGRES_TESTS = '1'
$env:OCR_TEST_FONT = 'C:\Windows\Fonts\arial.ttf'
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m alembic check
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python check_demo.py
```

Đọc số ca bị bỏ qua khi máy thiếu mô hình hoặc biến môi trường. Kiểm tra OCR dùng ảnh chữ dựng trong test, chỉ xác nhận đường chạy. Xem [đánh giá ngoài nguồn](EXTERNAL.md) để biết kết quả URL và giới hạn OCR. Không dùng kết quả kiểm thử phần mềm để suy ra độ chính xác phát hiện lừa đảo ngoài thực tế.

## Bản demo huấn luyện tại chỗ và đánh giá ngưỡng v2

- Windows, Python 3.11.9 và Node.js 24. Pytest dữ liệu 46 đạt, backend 69 đạt gồm PostgreSQL 18 tạm, OCR và chuyển mô hình. Alembic upgrade head và check đạt. Vitest 16 đạt. TypeScript và Vite build thành công. `backend/check_demo.py` đạt 9/9.
- Bản sao nguồn ban đầu không chứa môi trường, dữ liệu hay trọng số. Đã tải CSV đúng SHA-256, dựng v2 và fit lại. Lần chạy đầu trùng cổng 8080. Sau khi sửa cổng mặc định và chạy lại trên bản sao này, giao diện trả HTTP 200, SMS báo nguồn `refit`, [200 lượt đo](LATENCY.json) hoàn tất. URL thử nghiệm IP dùng riêng cho tài liệu trả mức cao.
- Đã chạy [thử nghiệm validation và kiểm tra chính sách cảnh báo](DECISIONS.md). Xem [phép đo chuyển nguồn bổ sung sau đợt này](EXTERNAL.md#sms).
- Docker Compose config đạt khi bật và tắt OCR. Build cục bộ thất bại ở bước Docker ghi vào `containerd/metadata` với lỗi `read-only file system`. Trên GitHub, [lần chạy 52488694117 của commit 9cf0cf5](https://github.com/Coding-Hater/vietshield-ai/actions/runs/52488694117) đạt cả bốn job dataset, backend, frontend và compose, gồm build và kiểm tra qua nginx.
- [Ghi hình Chrome 2 phút 07 giây](demo/vietshield.webm) với API thật, máy chủ cục bộ và PostgreSQL tạm. Có một lần nạp PhoBERT trả 503 khi thử song song với bộ kiểm thử, chưa xác định nguyên nhân. Phiên ghi thành công đã nạp trước PhoBERT và OCR. PaddleOCR đọc “nhắn” thành “nhăn” trên ảnh tiêu đề, đã sửa tay trước khi gửi. Kiểm tra chuyển mô hình, bốn lượt lưu, xóa một lượt và tổng còn ba. Playwright không ghi nhận yêu cầu ngoài máy từ trang trong phiên ghi. Đây là kiểm thử giao diện với nội dung minh họa.

## Đợt kiểm tra chuyển nguồn

Windows, Python 3.11.9, Node.js 24, PostgreSQL 18 tạm. Kiểm thử cục bộ với baseline và PhoBERT v1/v2, PaddleOCR và font tiếng Việt.

| Kiểm tra | Kết quả |
|---|---|
| Pytest dữ liệu | 56 đạt, gồm lọc nhóm và kiểm tra tính nhất quán của báo cáo với hai README |
| Pytest backend | 75 đạt, hai cảnh báo từ OpenTelemetry và môi trường Paddle không có ccache |
| Alembic và kiểm tra demo | upgrade head, check và 9/9 mục của check_demo.py đạt |
| Vitest và build | 16 đạt, TypeScript và Vite build thành công |
| Tái lập ma trận TF-IDF | Dự đoán theo lô khớp đường suy luận từng tin trên test v2 và cả hai nguồn bổ sung |
| Đánh giá SMS và URL | [Bản ghi nguồn, lọc trùng, ma trận và các giới hạn](EXTERNAL.md) |
| OCR | Đo kỹ thuật trên sáu tiêu đề UI. Chưa chạy trên ảnh SMS thật vì thiếu ảnh được phép sử dụng có bản chép tay |
| Tải API | [Hai mức đồng thời trên tập validation](VALIDATION_LATENCY.json), chạy trong tiến trình và tắt lưu lịch sử |

Không huấn luyện lại, thay trọng số hay chỉnh ngưỡng trong đợt này. Các lệnh đo chỉ in số liệu tổng hợp. Đối chiếu dữ liệu ngoài và mô hình cần tệp được cấp phép tại máy. CI kiểm tra số liệu công bố và logic bằng các ca kỹ thuật, không tải dữ liệu ngoài.

## Thích nghi SMS v3

Chạy cục bộ trên Windows, Python 3.11.9, scikit-learn 1.9.1, RTX 4050 Laptop GPU, PyTorch 2.8.0+cu128 và Transformers 4.57.3. [Báo cáo và lệnh tái lập](ADAPTATION.md).

- Chốt [giao thức](V3_PROTOCOL.md) trước khi huấn luyện. [Bản chia](V3_SPLIT.json) tách 2.134 / 712 / 712 nhóm bổ sung. Không chấm lại test v2.
- Khóa [lựa chọn trên validation](V3_SELECTION.json) ở commit `c8ee856`. Tái dựng đúng mã băm hệ số TF-IDF, đối chiếu ma trận [phân tích độ phủ](V3_AUDIT.json) và xác minh mã băm các tệp PhoBERT.
- Lần xác nhận đầu dừng trước khi tính điểm do vector 0. Commit `72bd1f8` bổ sung cách báo cáo độ phủ. [Kết quả](V3_CONFIRMATION.json) dùng cùng lựa chọn, gồm 712 nhóm và phép đo bổ sung TF-IDF trên 711 nhóm cùng có đặc trưng.
- Chạy `python -m pytest -q dataset_pipeline/tests` tại gốc repo, **70 kiểm thử đạt**. Các kiểm thử kiểm tra tính nhất quán của số liệu và chuỗi mã băm bản chia → lựa chọn → kết quả. CI không huấn luyện lại hay tải trọng số.

## So sánh nhiều seed trên nguồn SMS khác

Chạy thêm seed 17 và 73 trên cùng máy với v3. Giữ nguyên seed 42 và cách chọn ứng viên. [Khóa đánh giá](MULTISEED_LOCK.json) lưu ở `4da90b7` trước khi chấm [21 nhóm](REPORTED_SMS.md). Chỉ đối chiếu độ trùng với các tập cũ, không tối ưu trên test. [Bảng theo seed](MULTISEED.md) và [JSON kết quả](MULTISEED_RESULTS.json) bao gồm độ lệch chuẩn mẫu và khoảng bootstrap ghép cặp theo nhóm.

Pytest dữ liệu cục bộ đạt **80/80**. Kiểm tra logic lọc trùng, mã băm, lựa chọn trên validation, số liệu từ ma trận, thống kê từng cặp và hai README. Các kiểm thử không thay thế việc thẩm định nhãn hoặc đo trên dữ liệu thực địa được thu thập có sự đồng ý.

## Mở rộng tập trích dẫn độc lập

Đã chấm TF-IDF và PhoBERT v2/v3, seed 17, 42 và 73, trên [đợt mở rộng](SMS_EXTENSION.md). Khóa ban đầu ở `6ba2fbf`. Phát hiện lỗi nhóm N06 sau khi chấm. Giữ [báo cáo ban đầu](SMS_EXTENSION_RESULTS.json), khóa [hiệu đính](SMS_EXTENSION_REVIEW.json) tại `48c3027` rồi chấm lại [20 nhóm](SMS_EXTENSION_R1_RESULTS.json). Không thay nhãn, bản chép, ngưỡng hay lựa chọn mô hình. Kết quả gộp sử dụng 21 nhóm cũ và 20 nhóm mới.

Đã dựng riêng cả hai bản chia trong thư mục tạm và đối chiếu mã băm với khóa tương ứng. Kết quả trong `artifacts` khớp JSON chuẩn hóa đã công bố. Chạy `python -m pytest -q dataset_pipeline/tests` trên máy, **94/94 đạt**. Kiểm thử công khai kiểm tra số liệu và chuỗi mã băm, không tải bản chép hay trọng số.

## Quy trình SMS tự nguyện

- Trước thay đổi, 94 kiểm thử dữ liệu đạt. Sau khi thêm [19 ca kiểm thử](../dataset_pipeline/tests/test_field_sms.py), chạy `python -m pytest -q dataset_pipeline/tests` trên máy, **113/113 đạt**.
- Đã thử `init`, `status` và từ chối `collect` tại terminal Windows trong thư mục tạm. Hủy trước khi đọc SMS, kiểm tra sổ vẫn rỗng. Các bước từ duyệt đến thu hồi sau xuất được kiểm thử tự động bằng token kỹ thuật, không phải tin nghiên cứu.
- [Quy trình thực địa](FIELD_SMS.md) chưa chạy với người tham gia và hai người gán nhãn thực. Chưa có số liệu đồng thuận, mẫu thực địa hay kết quả mô hình trên nguồn này.

### Chuẩn bị đối chiếu thực địa

Đã chạy `python -m dataset_pipeline.field_eval` trong môi trường mô hình, đọc và xác minh 9.295 bản ghi tham chiếu, kiểm tra lựa chọn ba seed và tái dựng TF-IDF. Lệnh khóa từ chối đợt trống đúng dự kiến. Pytest dữ liệu đạt 117/117, gồm [kiểm tra liên kết bắc cầu, thiếu nguồn, sai khóa và bản xuất bị sửa](../dataset_pipeline/tests/test_field_eval.py). Chưa chạy đối chiếu tin người tham gia, khóa tập thật hoặc suy luận v2/v3 do chưa có tin đủ điều kiện.
