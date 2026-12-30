# Thu thập SMS tự nguyện tại máy

**Đã dừng thu thập cá nhân.** Đợt `dot-a` đã đóng khi còn rỗng bằng `python -m dataset_pipeline.field close dot-a`. Không mở lại đợt. Các bước dưới đây là tài liệu của quy trình lưu trữ. Nghiên cứu hiện dùng [nguồn công khai](BILINGUAL.md).

Luồng này tạo **ứng viên đánh giá ngoài nguồn**. Chưa có người tham gia hay kết quả gán nhãn thực địa trong repo. Không nhập tin từ lịch sử phân tích, ảnh, cuộc gọi, ứng dụng chat, bài báo hoặc tin tự soạn. Không chuyển tin, đường dẫn, mã rút lại hay hồ sơ riêng qua GitHub, Colab, chat hoặc dịch vụ lưu trữ trực tuyến.

[Phiếu thông tin cho người tham gia](SMS_PARTICIPANT.md) · [Mã xử lý](../dataset_pipeline/field_sms.py) · [Giao diện dòng lệnh](../dataset_pipeline/field.py) · [Kiểm thử](../dataset_pipeline/tests/test_field_sms.py)

## 1. Chuẩn bị trước khi mời người nhận

Chọn một điều phối viên giữ hồ sơ và hai người gán nhãn khác nhau. Giao mỗi người một mã riêng dạng `R` kèm ba chữ số, lưu ánh xạ riêng và không dùng tên, số điện thoại hoặc mã sinh viên. Không dùng chung thư mục làm việc. Chỉ điều phối viên truy cập máy chứa hồ sơ. Nếu hai sinh viên cùng gán nhãn, nhờ một người khác điều phối để giữ kín ngữ cảnh và phiếu trả lời. Nếu đã thấy căn cứ hoặc nhãn từ trước, không tuyên bố lượt đó là độc lập.

Chuẩn bị máy tin cậy, ổ đĩa được bảo vệ, tài khoản riêng, tắt ghi phiên terminal, đồng bộ clipboard và sao lưu tự động thư mục nghiên cứu. Dùng terminal mới, không chiếu màn hình. Chỉ chạy lệnh sau khi đã thống nhất người chịu trách nhiệm, kênh rút lại, thời hạn, phạm vi nghiên cứu và thủ tục của đơn vị. Không thu nhận tin chứa thông tin nhạy cảm hoặc có thể nhận diện người thứ ba.

Tại thư mục gốc với Python 3.11, chuẩn bị môi trường trước buổi thu thập. Ví dụ dưới đây dùng mã đợt `dot-a`, không phải dữ liệu nghiên cứu.

```powershell
python -m pip install -r dataset_pipeline/requirements-dev.txt
python -m dataset_pipeline.field init dot-a --days 30
python -m dataset_pipeline.field status dot-a
```

Mặc định 30 ngày kể từ lúc tạo đợt. Hạn chung hiển thị trước khi nhập. Dữ liệu nằm tại `data/private/field/dot-a/`. Chỉ làm việc trên một máy điều phối. Một đợt có một tệp `study.vsms.json` chứa hồ sơ đã che và các lượt gán nhãn. Tệp này **không được mã hóa bởi công cụ**. Công cụ đặt quyền cục bộ hạn chế khi hệ điều hành hỗ trợ. Trên Windows cần kiểm tra quyền thư mục. Các mã băm phát hiện thay đổi ngoài ý muốn, người kiểm soát cả tệp và mã nguồn vẫn có thể sửa hồ sơ.

### Chọn mẫu trước khi biết dự đoán

- Ghi kế hoạch tuyển người, khoảng thời gian nhận tin, thời hạn đóng đợt, điều kiện loại và kênh xác minh vào sổ nghiên cứu riêng trước khi thu. Hỏi người nhận có chắc đây là **SMS**, không phải RCS hoặc ứng dụng chat. Loại nếu không phân biệt được.
- Mời cả người chưa từng báo cáo lừa đảo. Trong đợt lấy mẫu thông thường, đề nghị mỗi người tự chọn tin đủ điều kiện gần nhất trong khoảng đã thống nhất. Không chỉ mời người gặp sự cố. Dùng một tin mỗi người trong một đợt và không nộp lại tin ở đợt sau. Đây là cam kết vận hành, công cụ không lưu định danh để nhận ra cùng thuê bao.
- Ghi nhận các mảng tài chính, viễn thông, mua bán, dịch vụ công, cá nhân và khác. Tránh chỉ lấy mẫu có URL hoặc nhắc OTP. Nếu cần chủ động bổ sung các vụ lừa đảo đã xác minh, tạo đợt riêng và báo cáo riêng. Không suy ra tỷ lệ lừa đảo trong cộng đồng từ mẫu này.
- Không xem dự đoán v2/v3 trong lúc nhận, gán nhãn, phân xử và chốt dữ liệu. Không loại tin do mô hình phân loại sai.

## 2. Người nhận tự đóng góp từng SMS

Đưa [phiếu thông tin](SMS_PARTICIPANT.md) cho người nhận, điền kênh liên hệ trên bản riêng. Mở terminal riêng cho từng lượt và để người nhận tự thao tác có giám sát. Đây là công cụ cho người điều phối, không cung cấp tài khoản máy hay toàn quyền truy cập thư mục cho người tham gia.

```powershell
python -m dataset_pipeline.field collect dot-a
```

1. Lệnh trình bày mục đích, người được xem, rủi ro, hạn và cách rút lại. Chỉ `DONG Y` mới mở ô nhập. Không đồng ý thì dừng trước khi đọc SMS.
2. Người nhận bỏ trước họ tên, địa chỉ, số tài khoản, OTP, mật khẩu, mã đơn, số điện thoại, thông tin nhạy cảm và chi tiết dễ nhận ra. Có thể dùng `[TEN]`, `[DIA_CHI]`, `[MA_GIAO_DICH]` hoặc `[URL]`. Nhập một tin trên một dòng. Không truyền SMS qua tham số dòng lệnh. Không truy cập liên kết trong tin.
3. Chương trình che thêm bằng bộ xử lý văn bản v2 tại máy. Người nhận xem bản sẽ lưu trên màn hình, gõ `DA RA` nếu đã kiểm tra. Nếu còn chi tiết riêng hoặc nội dung sai, hủy và nhập lại. Quy tắc không nhận ra mọi tên riêng, biệt danh hay địa chỉ.
4. Chọn lĩnh vực và ngữ cảnh tự khai. `recognized` là nhận ra sự việc, `issuer_confirmed` là bên gửi có thật đã xác nhận, `issuer_denied` là bên bị mạo danh đã bác bỏ, `reported_fraud` là đã trình báo, `unknown` là chưa rõ. Đây chưa phải nhãn. Chỉ `LUU` mới ghi bản đã che. Có thể nhấn Ctrl+C để hủy trước khi lưu.
5. Giao riêng mã đợt và mã rút lại cho người nhận, không chụp màn hình chứa tin. Đóng terminal và xóa clipboard sau mỗi lượt. Công cụ lưu băm của mã rút lại, ngày, phiên bản thông báo, hai xác nhận và băm ràng buộc nội dung đã duyệt với đợt và ngữ cảnh. Không ghi tin thô, tên hoặc số thuê bao vào sổ. Dùng mã đợt mới nếu cần thay nội dung thông báo.

## 3. Duyệt riêng tư và phát phiếu

```powershell
python -m dataset_pipeline.field review dot-a
python -m dataset_pipeline.field assign dot-a
```

Điều phối viên xem từng bản đã che. Chọn `exclude` để xóa tin còn nhận diện được, sai kênh hoặc không đủ quyền. Nếu cần che thêm, người nhận phải xem và duyệt lại bằng lượt đóng góp mới trước khi phát phiếu. Chọn `approve` khi đạt. Gán cùng mã chiến dịch dạng `C` và 3–6 chữ số khi có căn cứ, để trống nếu chưa biết. Không nhập tên hoặc số riêng làm mã. `review` và `resolve` lưu sau từng quyết định, có thể chạy lại để làm tiếp sau khi dừng.

`assign` đóng thu thập khi còn ít nhất một tin và tất cả đã được duyệt. Không thêm mẫu sau khi đóng, kể cả khi cần phát lại phiếu do rút đồng ý. Chỉ chuyển `a.vsms.json` cho A và `b.vsms.json` cho B bằng phương tiện ngoại tuyến được phép. Hai phiếu chứa cùng nội dung, mã nhiệm vụ ngẫu nhiên riêng, thứ tự khác nhau nếu có nhiều tin, phiên bản, lượt và hạn. Không gửi thư mục đợt, chứng cứ, phiếu còn lại hay dự đoán. Không sửa JSON bằng tay.

## 4. Hai người gán nhãn độc lập

Mỗi người dùng một bản mã nguồn sạch trên máy riêng, chỉ cần Python 3.11 cho lệnh `label`. Đặt phiếu ở thư mục riêng ngoài Git. Ví dụ A chạy tại thư mục gốc của bản mã nguồn riêng, B dùng tệp của B.

```powershell
python -m dataset_pipeline.field label D:\phieu-rieng\a.vsms.json
```

Nhập mã người gán do điều phối viên cấp. Đánh giá độc lập, không dùng AI, không tra liên kết, không trao đổi nhãn. Xem xét hành vi được yêu cầu và ngữ cảnh thể hiện trong tin.

| Nhãn | Tiêu chí cho lượt đọc riêng |
|---|---|
| `scam` | Có dấu hiệu cụ thể về mạo danh hoặc thủ đoạn trục lợi, dụ chuyển tiền, lấy thông tin hoặc mã truy cập. |
| `legitimate` | Có căn cứ nội dung phù hợp giao tiếp hoặc thông báo thật. |
| `uncertain` | Thiếu ngữ cảnh, quảng cáo đơn thuần, dấu hiệu mâu thuẫn, quá nhiều phần bị che hoặc chỉ có lỗi chính tả, URL, giọng gấp gáp. |

Gõ `DOC LAP` khi đã hoàn thành một lượt. Dừng trước khi nộp sẽ mất lượt chưa lưu. Chỉ trả `a.answers.vsms.json` hoặc `b.answers.vsms.json` cho điều phối viên. Câu trả lời không chứa văn bản SMS. Điều phối viên đặt cả hai tệp vào đúng thư mục đợt và không mở từng tệp trước khi nhận đủ. Công cụ kiểm tra mã người khác nhau, cam kết độc lập, đúng băm phiếu, đủ các mã nhiệm vụ và mỗi mã đúng một nhãn. Không xác thực danh tính thực của người gán hoặc ngăn trao đổi bên ngoài.

## 5. Phân xử và kiểm tra chất lượng

```powershell
python -m dataset_pipeline.field pair dot-a
python -m dataset_pipeline.field resolve dot-a
python -m dataset_pipeline.field export dot-a
python -m dataset_pipeline.field status dot-a
```

Chỉ khi đã ghép đủ hai phiếu mới mở bước phân xử. Kiểm tra bằng chứng được phép xem cho **từng tin**, kể cả khi hai người nhất trí. Không lưu ảnh giao dịch, đường dẫn, số tài khoản hoặc tài liệu nhận dạng. Dùng xác nhận đã có qua kênh tin cậy, không gọi số hay bấm liên kết trong SMS. Người phân xử chịu trách nhiệm xác minh, phần mềm chỉ ghi quyết định và kiểm tra mã căn cứ.

| Quyết định | Căn cứ |
|---|---|
| `scam` | `issuer_denied` khi bên bị mạo danh đã bác bỏ tin cụ thể, hoặc `authority_confirmed_fraud` khi cơ quan có thẩm quyền xác nhận vụ việc. Đã trình báo chưa đủ kết luận. |
| `legitimate` | `issuer_confirmed` khi xác nhận đúng thông báo, hoặc `recipient_confirmed_event` khi người nhận thực sự đối chiếu được sự kiện hoặc giao dịch tương ứng. |
| `exclude` | `insufficient` khi thiếu căn cứ hoặc mâu thuẫn chưa giải quyết được, `advertising` khi chỉ là quảng cáo. |
| `remove` | Phát hiện sót dữ liệu riêng. Xóa tin và hủy các phiếu cả đợt, sau đó thu hồi bản sao, rà lại và phát lượt mới. |

Với bất đồng hoặc một trong hai người chọn `uncertain`, đối chiếu bằng chứng sau hai lượt đọc rồi thống nhất quyết định. Cả hai cùng chọn `uncertain` vẫn cần phân xử. Nếu bằng chứng trái với hai nhãn xác định giống nhau, chỉ có thể loại. Giữ nguyên hai lượt gốc. Không sửa nhãn để đạt điểm đồng thuận mong muốn.

**Thống kê trước phân xử.** Đếm đúng số cặp, số khớp, số bất đồng và số cặp có ít nhất một `uncertain`. Tỷ lệ khớp quan sát là số khớp chia tổng số cặp. Tỷ lệ khớp kỳ vọng là tổng tích hai tỷ lệ theo từng nhãn của A và B. Cohen’s κ bằng hiệu giữa tỷ lệ quan sát và kỳ vọng chia cho một trừ tỷ lệ kỳ vọng. Ghi `null` nếu mẫu số bằng 0. Tính trên cả ba nhãn trước loại trùng. Đồng thuận cao không chứng minh nhãn đúng.

**Đầu ra riêng.** `candidates.vsms.json` lưu các hàng `text,label,group_id`, số liệu tổng hợp, băm nội dung và hạn sử dụng. Gom theo chiến dịch, khóa trùng sau che, mẫu bỏ dấu và Jaccard bộ ba ký tự từ 0,85 trên mẫu dài ít nhất 24 ký tự. Dừng khi cùng nhóm có nhãn mâu thuẫn. Mỗi nhóm giữ một đại diện theo thứ tự băm cố định. `status` kiểm tra lại bản xuất với hồ sơ.

Đầu ra luôn có `prior_overlap_checked=false` vì đây mới là ứng viên. Không chuyển ứng viên vào tập train, validation, Colab, bản demo hay notebook. Chỉ công bố số tổng hợp sau khi rà nguy cơ nhận diện ở nhóm nhỏ.

### Đối chiếu nguồn và chấm đợt thực địa đầu tiên

Chạy trên máy có đủ dữ liệu riêng và [môi trường ba seed](MULTISEED.md). Lệnh đầu kiểm tra nguồn, lựa chọn mô hình và tái dựng TF-IDF trên train cũ. Hai lệnh cuối chỉ dùng sau khi hoàn tất `export`. Tất cả chạy tại gốc repo.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:PYTHONUTF8 = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$py = 'artifacts/.phobert-env/Scripts/python.exe'
& $py -m dataset_pipeline.field_eval
if ($LASTEXITCODE) { throw 'Thiếu nguồn hoặc mô hình' }
& $py -m dataset_pipeline.field lock dot-a
if ($LASTEXITCODE) { throw 'Chưa khóa được' }
$sha = Read-Host 'Nhập SHA-256 vừa ghi riêng trong sổ nghiên cứu'
& $py -m dataset_pipeline.field evaluate dot-a $sha
```

[Mã kiểm tra](../dataset_pipeline/field_eval.py) đọc 2.991 dòng gốc, 5.819 dòng ham/spam, 401 dòng Thormia, toàn bộ 36 và 23 bản chép hai đợt công khai kể cả tin bị loại. Gói cục bộ `scamshield-vn-vietnamese-scam-and-phishing-detection/source.zip` bổ sung 25 bản ghi message được đánh dấu tạo sinh, chỉ để chặn trùng. Không dùng bất kỳ dòng tham chiếu nào làm mẫu thực địa. Không truy cập đường dẫn trong tin. Thiếu nguồn hoặc sai mã băm thì dừng.

Rà sự việc trùng thủ công trước khi phát phiếu. Bước khóa đối chiếu mọi thành viên đủ căn cứ, kể cả các tin đã gộp lúc xuất. Áp dụng [khóa mẫu, bỏ dấu và Jaccard 0,85 / 0,65](SMS_EXTENSION_PROTOCOL.md). Nếu một tin chạm nguồn cũ hoặc nhóm mâu thuẫn nhãn, bỏ toàn bộ nhóm liên thông. Mỗi nhóm còn lại lấy một đại diện theo băm với seed 42. Cần đủ hai lớp để so sánh. Phạm vi hiện tại là đợt thực địa đầu tiên. Khi có đợt tiếp theo, phải bổ sung đối chiếu với các đợt thực địa đã dùng trong phạm vi quyền còn hiệu lực trước khi tuyên bố độc lập.

`evaluation-lock.vsms.json` lưu băm hồ sơ, nguồn, tập sau lọc, cấu hình và số lượng, không chép thêm nội dung. Giữ SHA-256 do lệnh in ra trước khi chấm. Nếu gián đoạn sau bước khóa, chỉ chạy lại bước đánh giá với mã đã ghi. Không ghi đè khóa hoặc báo cáo. Khi rút lại hoặc dọn hồ sơ hết hạn, cả khóa và báo cáo tại máy cũng bị xóa.

`evaluation-result.vsms.json` lưu ma trận, thống kê theo seed và khoảng bootstrap ghép cặp trên nhóm mới. Giữ [khóa mô hình](MULTISEED_LOCK.json), seed 17, 42, 73 và mốc 0,5. Không chọn lại theo test, không gộp kết quả với bài báo. Chỉ báo cáo sau khi có dữ liệu và xác nhận còn quyền sử dụng.

## 6. Rút lại, hết hạn và xử lý sự cố

```powershell
python -m dataset_pipeline.field withdraw dot-a
python -m dataset_pipeline.field status dot-a
```

- Người nhận cung cấp mã rút qua kênh riêng. Nhập mã tại lời nhắc ẩn. Không đưa mã vào lệnh hay log. Nếu mã đúng, công cụ xóa tin trên máy điều phối và hủy cả lượt phân công, hai phiếu, các tệp trả lời tại chỗ, phân xử và bản xuất. Phiếu cũ bị từ chối sau khi phát lại. Không có cơ chế tìm tin qua tên hoặc số thuê bao khi mất mã.
- Điều phối viên phải yêu cầu A và B dừng, xóa toàn bộ bản sao và xác nhận, kể cả tệp sao lưu, trước khi tiếp tục. Phần mềm không thể xóa dữ liệu trên máy khác. Nếu đã xem nhãn đối phương, dùng người gán mới hoặc dừng đợt. Không sử dụng lại các bản xuất cũ.
- Chạy `status` đầu mỗi buổi và đúng ngày hết hạn. Khi đã hết hạn, thao tác trên đợt sẽ dọn các tệp do công cụ quản lý trong thư mục đợt. Không có dịch vụ nền. Không mở công cụ thì tệp vẫn còn trên đĩa. Máy người gán từ chối phiếu hết hạn, người giữ tệp phải tự xóa. Xóa tệp không bảo đảm xóa vật lý trên mọi thiết bị.
- Sau sự cố mất điện, xác minh không còn phiên điều phối trước khi xử lý `.field-lock` hoặc tệp tạm còn sót. Không tự sửa băm, phiếu hay hồ sơ. Nếu không đối chiếu được phạm vi đồng ý và phiên bản, ngừng sử dụng và thu hồi đợt.

## Kiểm thử

```powershell
python -m pytest -q dataset_pipeline/tests/test_field_sms.py
python -m pytest -q dataset_pipeline/tests
```

Các ca kỹ thuật trong thư mục tạm kiểm tra điều kiện đồng ý, duyệt, tính riêng biệt của phiếu, đồng thuận, rút lại, che và xóa dữ liệu. Chưa dùng chúng làm dữ liệu đo mô hình hay báo cáo mức đồng thuận thực tế.
