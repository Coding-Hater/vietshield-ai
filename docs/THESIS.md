# VietShield AI

## Báo cáo đồ án tốt nghiệp

Nghiên cứu và xây dựng hệ thống phát hiện, phân tích và cảnh báo lừa đảo trực tuyến tiếng Việt dựa trên trí tuệ nhân tạo

### Tóm tắt

Đồ án nghiên cứu khả năng nhận diện tin nhắn tiếng Việt cần được xác minh trước khi người nhận làm theo yêu cầu của người gửi. Nhóm xây dựng ứng dụng VietShield AI, so sánh hai mô hình phân loại SMS và tích hợp hai công cụ hỗ trợ là nhận dạng chữ từ ảnh và kiểm tra cấu trúc đường dẫn.

Nguồn dữ liệu công khai gộp tin rác với lừa đảo [1]. Sau khi che thông tin định danh, loại mẫu trùng và giữ các tin gần giống trong cùng nhóm, nhóm nghiên cứu thu được 2.263 tin. Hai mô hình dùng chung bản chia. Trên 454 tin kiểm thử của v1, TF-IDF ký tự kết hợp hồi quy logistic đạt macro F1 93,90%. PhoBERT đạt 96,28%. Số tin phân loại sai lần lượt là 23 và 14. Trên v2 với ba seed, Macro-F1 trung bình của PhoBERT là 96,04%, độ lệch chuẩn 0,44 điểm phần trăm.

Trên CPU của máy thí nghiệm, mô hình tuyến tính trả kết quả nhanh hơn và cho phép diễn giải trực tiếp đóng góp của đặc trưng. Nhóm chọn mô hình này làm mặc định và cho phép chuyển sang PhoBERT. Bằng chứng thực nghiệm chỉ hỗ trợ kết luận về phân loại nhãn gộp trong bộ SMS đang xét. Cần nhãn xác minh độc lập để ước lượng khả năng phát hiện riêng hành vi lừa đảo.

Từ khóa gồm SMS tiếng Việt, phân loại văn bản, TF-IDF, PhoBERT, chia tập theo nhóm và cảnh báo rủi ro.

### Bố cục

Chương 1–4 trình bày bài toán, dữ liệu, phương pháp và hệ thống. Chương 5–7 phân tích kết quả, ngưỡng cảnh báo và giới hạn của v1. Chương 8–9 đánh giá v2. Chương 10–11 khảo sát thay đổi nguồn, mô hình song ngữ và phạm vi bản trình diễn 1.0.0.

## 1. Bài toán và câu hỏi nghiên cứu

### 1.1. Quyết định mà hệ thống hỗ trợ

Người nhận SMS có thể gặp một thông báo yêu cầu xác nhận giao dịch. Cả ngân hàng thật lẫn người mạo danh đều có thể dùng các từ “giao dịch” hay “xác thực”. Chỉ cần dựa vào sự xuất hiện của một từ, hệ thống dễ cảnh báo nhầm. Ngược lại, một yêu cầu nguy hiểm có thể dùng câu chữ rất thông thường.

VietShield AI giúp người nhận quyết định có nên dừng thao tác để xác minh qua kênh chính thức. Ứng dụng đưa ra mức cảnh báo, lý do trong phạm vi mô hình hỗ trợ và hành động đề xuất. Ứng dụng không xác nhận danh tính người gửi, không kiểm chứng giao dịch và không tự truy cập địa chỉ trong tin.

### 1.2. Phạm vi đo lường

Mỗi quan sát là một SMS. Nhãn âm là hợp lệ, nhãn dương là rác hoặc lừa đảo theo nguồn [1]. Một quảng cáo không mong muốn có thể mang nhãn dương dù không có bằng chứng chiếm đoạt tài sản. Vì vậy, một dự đoán đúng theo nhãn nguồn vẫn chưa chứng minh ý đồ của người gửi.

Nghiên cứu đối chiếu mô hình tuyến tính dùng chuỗi ký tự với PhoBERT, mô hình ngôn ngữ tiền huấn luyện cho tiếng Việt [2]. Cả hai nhận cùng văn bản đã che định danh. Đầu vào ảnh được chuyển thành chữ và người dùng có thể sửa trước khi phân loại. Đường dẫn có bộ quy tắc riêng.

### 1.3. Câu hỏi và tiêu chí đánh giá

Câu hỏi thứ nhất là hai mô hình khác nhau ra sao về macro F1, cảnh báo nhầm và bỏ sót khi các tin gần trùng không bị tách sang nhiều tập. Nhóm dùng macro F1 làm chỉ số chính và báo cáo cả số lỗi tuyệt đối.

Câu hỏi thứ hai là chênh lệch kết quả có đi kèm chi phí suy luận hay mất khả năng giải thích hay không. Nhóm đo thời gian trên CPU ở cùng điều kiện và phân tích thông tin có thể cung cấp cho người dùng.

Câu hỏi thứ ba là cách chuyển điểm liên tục thành khuyến nghị. Nhóm chọn các ngưỡng trên tập xác thực, tách biệt với phép so sánh nhãn trên tập kiểm thử.

## 2. Dữ liệu và kiểm soát trùng lặp

### 2.1. Nguồn và xử lý riêng tư

Tệp full_dataset.csv ở phiên bản a90e2bd gồm 2.991 SMS, với 2.193 tin hợp lệ và 798 tin thuộc lớp gộp [1]. Nhóm giữ sơ đồ nhãn của nguồn. Quy trình chuẩn hóa Unicode, khoảng trắng và thay các mẫu địa chỉ, thư điện tử, mã xác thực, số điện thoại cùng chuỗi số bằng ký hiệu tương ứng. Có 2.557 dòng thay đổi sau xử lý [4].

Bộ dò theo mẫu tìm thấy 178 dòng có chuỗi số gần từ khóa OTP trước khi xử lý và không còn dòng khớp sau đó. Phép kiểm tra này không bao quát nhận dạng qua ngữ cảnh. Nhóm giữ tệp ngoài Git và thực hiện thí nghiệm cục bộ. Bản phát hành chưa được duyệt để đưa lên Colab.

| Quyết định loại mẫu | Số dòng |
|---|---:|
| Bản trùng ngoài bản được giữ | 696 |
| Thiếu nội dung sau che | 23 |
| Khóa trùng có nhãn mâu thuẫn | 6 |
| Còn dấu hiệu định danh hoặc che chưa ổn định | 3 |
| Tổng số dòng loại | 728 |

### 2.2. Tạo nhóm và chia tập

Mỗi tin là một đỉnh. Nhóm nối các đỉnh có cùng khóa chuẩn hóa, văn bản đã che hoặc mẫu bỏ dấu câu. Với mẫu dài tối thiểu 24 ký tự, nhóm còn tính Jaccard trên tập bộ ba ký tự, bằng số phần tử giao chia cho số phần tử hợp. Cặp đạt từ 0,85 được nối. Mỗi thành phần liên thông trở thành một nhóm. Cách này giữ cả chuỗi A gần B, B gần C trong một tập dù A và C có thể khác nhau.

| Tập | Hợp lệ | Rác hoặc lừa đảo | Tổng | Nhóm |
|---|---:|---:|---:|---:|
| Huấn luyện | 962 | 395 | 1.357 | 1.164 |
| Xác thực | 320 | 132 | 452 | 389 |
| Kiểm thử | 322 | 132 | 454 | 389 |
| Tổng | 1.604 | 659 | 2.263 | 1.942 |

StratifiedGroupKFold dùng năm phần và seed 42. Phần 0 dành cho kiểm thử, phần 1 cho xác thực, ba phần còn lại cho huấn luyện. Không có nhóm xuất hiện ở hai tập. Còn bốn nhóm gần trùng chứa hai nhãn khác nhau [4].

## 3. Mô hình và thiết kế thí nghiệm

### 3.1. TF-IDF và hồi quy logistic

Bộ biến đổi tách văn bản thành các chuỗi liên tiếp dài 3–5 ký tự. Một đặc trưng có trọng số cao khi xuất hiện trong tin nhưng ít phổ biến trong toàn tập huấn luyện. Cách biểu diễn này vẫn có thể giữ lại một phần tín hiệu khi người gửi thay đổi vài ký tự. Từ vựng và trọng số nghịch đảo tần suất tài liệu chỉ được học trên tập huấn luyện.

Với véc-tơ x, mô hình tính z = b + Σ wᵢxᵢ và điểm p = 1 / (1 + exp(−z)). Một tích wᵢxᵢ dương đẩy điểm về lớp gộp, tích âm đẩy theo chiều ngược lại. Giao diện chọn tối đa ba cụm mỗi chiều. Vì các chuỗi con có thể chồng lấp, một cụm được nêu không có nghĩa tự nó gây ra dự đoán.

Với C lần lượt bằng 0,1, 1 và 10, macro F1 trên xác thực đạt 41,45%, 91,15% và 94,34%. Nhóm giữ mô hình C = 10 đã học trên tập huấn luyện [4].

### 3.2. Tinh chỉnh PhoBERT

PhoBERT biểu diễn từ dựa trên ngữ cảnh [2]. VnCoreNLP tách từ tiếng Việt [3] trước khi bộ mã hóa chuyển câu thành token. Độ dài tối đa là 128 token. Tin dài hơn có thể mất phần cuối chứa yêu cầu quan trọng.

Nhóm tinh chỉnh cả bộ mã hóa và đầu phân loại trong ba epoch, dùng AdamW, tốc độ học 0,00002, weight decay 0,01, 51 bước khởi động, batch 8 và seed 42. Lần huấn luyện dùng RTX 4050 Laptop GPU với bfloat16. Macro F1 xác thực lần lượt đạt 92,69%, 93,98% và 94,32%. Nhóm giữ epoch 3 [5].

### 3.3. Đọc đúng các chỉ số

Precision là tỷ lệ nhãn dương thật trong số tin được dự đoán dương. Recall là tỷ lệ phát hiện trong số tin dương thật. F1 là trung bình điều hòa của precision và recall. Macro F1 lấy trung bình F1 của hai lớp, cho hai lớp trọng số ngang nhau. Accuracy đo tỷ lệ đúng trên tất cả tin. Nhóm giữ mốc phân loại 0,50 để so sánh hai mô hình và đánh giá ngưỡng cảnh báo riêng.

## 4. Kiến trúc và luồng sử dụng

### 4.1. Tổ chức hệ thống

React và TypeScript cung cấp giao diện tiếng Việt. Vite khi phát triển hoặc nginx khi triển khai chuyển yêu cầu đến FastAPI. Backend có các mô-đun phân tích, quản lý phiên bản và lưu trữ. PostgreSQL lưu kết quả tối thiểu và báo cáo phiên bản. Alembic quản lý thay đổi lược đồ [6].

Khi nhận văn bản, API giới hạn 2.000 ký tự, che định danh và kiểm tra lượng thông tin còn lại. Mô hình mặc định được xác minh SHA-256 trước khi nạp. Khi người dùng chọn PhoBERT, backend kiểm tra checkpoint, tài nguyên tách từ và cấu hình, rồi dùng tiến trình CPU riêng để tránh xung đột thư viện với PaddleOCR. Lựa chọn áp dụng cho phiên trình duyệt.

### 4.2. Nhập ảnh và đường dẫn

Với ảnh PNG hoặc JPEG, API giới hạn 5 MiB, 10 triệu điểm ảnh và 8.192 pixel mỗi chiều. PaddleOCR phát hiện vùng chữ rồi nhận dạng từng dòng. Các dòng có điểm dưới 0,5 bị loại. Người dùng đối chiếu và sửa chữ trước khi gửi sang mô hình SMS. Bước trích xuất không tự tạo bản ghi phân tích.

Với URL, hệ thống chỉ kiểm tra cấu trúc chuỗi. Các tín hiệu gồm HTTP, cổng bất thường, địa chỉ IP, tên miền quốc tế, nhiều tầng tên miền, độ dài lớn và thông tin trước dấu @ trong phần máy chủ. Bản luật v2 bổ sung dịch vụ rút gọn, đuôi miền cần lưu ý và dấu hiệu giả Vietcombank. Một tín hiệu thường cho mức trung bình. Giả thương hiệu, thông tin trước @ hoặc từ hai tín hiệu cho mức cao. Không có tín hiệu tạo mức thấp. Một tên miền tiếng Việt hợp pháp vẫn có thể bị cảnh báo, trong khi địa chỉ ngắn dùng HTTPS vẫn có thể nguy hiểm.

### 4.3. Quyền kiểm soát của người dùng

Lịch sử mặc định tắt. Khi bật, ứng dụng lưu thời gian, loại đầu vào, phiên bản, mức cảnh báo cùng nhãn và điểm nếu có. Nội dung tin, URL, ảnh và cụm giải thích không được ghi vào bảng lịch sử. Dashboard đếm lượt đã lưu theo ngày Việt Nam, loại đầu vào và mức cảnh báo. Một lượt không tương ứng với một vụ lừa đảo đã xác minh.

Khóa ngẫu nhiên trong cookie giới hạn truy cập theo trình duyệt. Ai dùng chung hồ sơ trình duyệt có thể xem cùng lịch sử. Người dùng có thể xóa từng dòng. Truy vấn loại bản ghi quá 30 ngày, tác vụ dọn chạy khi khởi động và mỗi giờ.

## 5. Kết quả và phân tích lỗi của v1

### 5.1. So sánh trên cùng tập kiểm thử

Trên 454 mẫu, đối chứng luôn dự đoán hợp lệ đạt accuracy 70,93% và macro F1 41,49%. Cách này bỏ sót toàn bộ 132 tin dương. Hai phương pháp học máy đều cải thiện kết quả trên cùng bản chia [4, 5]. Các chỉ số theo lớp trong bảng dưới dành cho lớp rác hoặc lừa đảo.

| Chỉ số | Baseline | PhoBERT |
|---|---:|---:|
| Accuracy | 94,93% | 96,92% |
| Macro F1 | 93,90% | 96,28% |
| Precision lớp gộp | 90,37% | 94,03% |
| Recall lớp gộp | 92,42% | 95,45% |
| F1 lớp gộp | 91,39% | 94,74% |

| Phân loại theo nhãn nguồn | Baseline | PhoBERT |
|---|---:|---:|
| Hợp lệ, dự đoán hợp lệ | 309 | 314 |
| Hợp lệ, cảnh báo nhầm | 13 | 8 |
| Lớp gộp, bỏ sót | 10 | 6 |
| Lớp gộp, phát hiện đúng | 122 | 126 |

### 5.2. Hai mô hình sai trên những tin nào?

Đối chiếu theo từng dòng cho thấy cả hai đúng ở 423 tin và cùng sai ở 6 tin. PhoBERT phân loại đúng 17 tin mà baseline sai. Ngược lại, có 8 tin baseline đúng nhưng PhoBERT sai. Chuyển sang PhoBERT giảm ròng 9 lỗi. Số liệu này giúp tránh suy luận rằng mọi dự đoán của mô hình lớn đều đáng tin cậy hơn [7].

### 5.3. Độ bất định của chênh lệch

Nhóm lấy mẫu có hoàn lại 389 nhóm kiểm thử, giữ toàn bộ tin trong mỗi nhóm và dùng cùng lượt rút cho cả hai mô hình. Với 10.000 lần lặp và seed 42, phân vị 2,5% và 97,5% của chênh lệch macro F1 giữa PhoBERT và baseline là −0,58 và +5,80 điểm phần trăm. Mức tăng quan sát là +2,38 điểm. Khoảng chứa 0 nên chưa đủ căn cứ khẳng định ưu thế ổn định. Phép lấy mẫu lại không bao gồm biến thiên do huấn luyện lại hoặc đổi nguồn dữ liệu [7].

## 6. Từ điểm mô hình v1 đến mức cảnh báo

### 6.1. Chọn ngưỡng bằng tập xác thực

Nhóm cố định hai tiêu chí vận hành. Ngưỡng thấp là mốc lớn nhất không vượt 0,50 mà các tin từ mốc này trở lên vẫn bao phủ ít nhất 95% lớp dương. Ngưỡng cao là mốc nhỏ nhất từ 0,50 có ít nhất 20 tin đạt mốc và precision từ 95%. Cách chọn ưu tiên hạn chế bỏ sót khi xếp mức thấp và tránh báo động quá mức ở nhóm cao [7].

Lưới bước 0,01 cho baseline hai mốc 0,40 và 0,64. Với PhoBERT, lưới này cho mốc dưới bằng 0, khiến mức thấp trống. Sau khi thấy hiện tượng đó trên tập xác thực, nhóm chia nhỏ khoảng từ 0 đến dưới 0,01 với bước 0,0001. Mốc dưới mới là 0,0089, mốc trên là 0,69. Đây là điều chỉnh thăm dò sau khi xem xác thực. Nhóm không dùng nhãn kiểm thử để tìm mốc.

| Mô hình và mức | Số tin xác thực | Số tin lớp gộp |
|---|---:|---:|
| Baseline thấp | 312 | 6 |
| Baseline trung bình | 25 | 15 |
| Baseline cao | 115 | 111 |
| PhoBERT thấp | 305 | 6 |
| PhoBERT trung bình | 23 | 8 |
| PhoBERT cao | 124 | 118 |

Cả hai mô hình giữ 126 trong 132 tin dương ở mức từ trung bình trở lên. Precision nhóm cao là 111/115 với baseline và 118/124 với PhoBERT. Vẫn có sáu tin dương ở mức thấp của mỗi mô hình. Các điểm chưa hiệu chỉnh thành xác suất. Cần xác nhận lại ngưỡng trên nguồn mới trước khi áp dụng rộng hơn.

### 6.2. Chi phí suy luận

Trên 32 tin xác thực sau ba lượt làm nóng, thời gian CPU trung vị của baseline là 1,16 ms mỗi tin và PhoBERT là 76,27 ms. Phân vị 95 lần lượt là 1,64 và 115,82 ms [5]. Đây là thời gian xử lý mô hình, chưa gồm truyền mạng, tải lần đầu, OCR hay ghi cơ sở dữ liệu. Với yêu cầu phản hồi nhanh và diễn giải được đóng góp, baseline là lựa chọn mặc định. Người dùng có thể chọn PhoBERT để đối chiếu.

## 7. Kiểm chứng, giới hạn và hướng phát triển

### 7.1. Kiểm chứng sản phẩm

Các kiểm thử dữ liệu đối chiếu mã băm, phân bố nhãn và điều kiện cách ly nhóm. Kiểm thử API dùng PostgreSQL tạm để kiểm tra di chuyển lược đồ, phân trang, giới hạn lưu giữ, truy cập giữa hai phiên và tổng hợp theo ngày. Kiểm thử React bao gồm trạng thái trống, lỗi, xác nhận xóa và chuyển phiên bản. Biên bản nghiệm thu tách các kiểm thử đã chạy khỏi điều kiện còn thiếu [8].

Với đường dẫn, kiểm thử chặn phân giải tên miền và kết nối socket trong tiến trình Python. Giao diện chỉ gửi chuỗi đến API nội bộ. Ở lần thử ban đầu, mô hình Latin PP-OCRv5 bỏ mất chữ “ắ” trên ảnh tiêu đề “Phân tích tin nhắn” [6]. Khi ghi hình bản trình diễn 1.0.0, mô hình đọc “nhắn” thành “nhăn”. Các lỗi này minh họa lý do cần rà lại chữ. Chưa có phép đo trên tập ảnh SMS thật.

### 7.2. Giới hạn của kết luận

Nhãn rác hoặc lừa đảo không phân biệt quảng cáo, giả mạo, dụ chuyển tiền và những trường hợp khó xác minh. Chưa có hai người gán nhãn độc lập cho toàn bộ dữ liệu. Quy tắc che định danh có thể loại luôn tín hiệu phân biệt hoặc để sót định danh theo ngữ cảnh. Các lần chạy v2 thay seed huấn luyện nhưng vẫn dùng cùng một nguồn và một bản chia. Những mẫu có cùng ý nghĩa nhưng câu chữ khác vẫn có thể lọt qua cách gom nhóm.

Các số đo SMS không phản ánh mức chính xác của việc nhận dạng chữ, đánh giá URL hay toàn bộ hành trình từ ảnh tới cảnh báo. Hệ thống không xác định trang đích thực tế và không theo chuyển hướng. Các mức cảnh báo của ba luồng không nên cộng thành một điểm chung.

### 7.3. Kết luận và ưu tiên tiếp theo

Đóng góp của đồ án là quy trình có thể kiểm tra từ dữ liệu đã gom nhóm đến hai mô hình thực nghiệm và ứng dụng chạy cục bộ. Nhóm ưu tiên xây dựng bộ kiểm thử mới theo thời gian và chiến dịch. Hai người gán nhãn độc lập, ghi bằng chứng, giữ lớp chưa xác định và giải quyết bất đồng trước khi đánh giá riêng từng loại.

Bước tiếp theo với ảnh là thu thập ảnh có đồng ý sử dụng, chép tay, đo tỷ lệ lỗi ký tự và số dự đoán đổi nhãn do OCR. Với URL, cần tập nhãn riêng và phân chia theo tên miền trước khi so sánh phương pháp học máy với quy tắc hiện có.

## 8. Đánh giá bổ sung trên SMS v2

### 8.1. Giữ nguyên mẫu và bản chia

V2 sửa hai trường hợp che nhầm ranh giới câu và tên đường. Đối chiếu từng dòng với v1 cho thấy chỉ hai tin train thay đổi, giữ nguyên nhãn, nhóm, validation và test. Nhóm huấn luyện lại cả hai mô hình. Với seed 42, baseline giữ 13 cảnh báo nhầm và 10 bỏ sót. PhoBERT có 9 cảnh báo nhầm và 5 bỏ sót. Tổng số lỗi không đổi so với v1 [9].

| Chỉ số v2, seed 42 | Baseline | PhoBERT |
|---|---:|---:|
| Accuracy | 94,93% | 96,92% |
| Macro-F1 | 93,90% | 96,29% |
| Precision lớp gộp | 90,37% | 93,38% |
| Recall lớp gộp | 92,42% | 96,21% |

Khoảng bootstrap 95% cho chênh lệch Macro-F1 giữa hai kiến trúc là −0,51 đến +5,80 điểm phần trăm. Chưa đủ bằng chứng để quy thay đổi cho cách che dữ liệu. Từ validation, baseline dùng mốc 0,40 và 0,64. PhoBERT v2 dùng 0,01 và 0,83. Trong 18 tin mức trung bình có điểm không quá 0,50 của PhoBERT, 4 tin mang nhãn dương. Giao diện ưu tiên lời khuyên xác minh thêm.

### 8.2. Độ ổn định qua ba seed

| Seed huấn luyện | Macro-F1 baseline | Macro-F1 PhoBERT |
|---|---:|---:|
| 17 | 93,90% | 96,29% |
| 42 | 93,90% | 96,29% |
| 73 | 93,90% | 95,53% |
| Trung bình ± độ lệch chuẩn mẫu | 93,90 ± 0,00% | 96,04 ± 0,44% |

Trong cả ba lần, validation chọn C bằng 10 và epoch 3. Baseline dùng L-BFGS trên dữ liệu cố định. PhoBERT đổi cách khởi tạo và thứ tự minibatch. Ba lần chạy chỉ mô tả một phần biến thiên huấn luyện [10].

## 9. Phân tích chẩn đoán ở seed 42

### 9.1. Nhóm lỗi và hiệu chỉnh

Trong 14 lượt sai của PhoBERT, 7 tin có liên kết đã che, 5 tin còn dấu che khác và 2 tin có tín hiệu xác thực hoặc thanh toán. Nhóm đếm theo tín hiệu đầu tiên phù hợp. Các dấu hiệu này gợi ý hướng rà soát, chưa xác nhận nguyên nhân. Danh sách 37 lượt sai của hai mô hình dùng mã ẩn danh [10].

Trên 454 tin, nhóm chia điểm thành 10 khoảng đều. ECE là trung bình có trọng số của chênh lệch tuyệt đối giữa điểm và tần suất dương trong từng khoảng. Brier là trung bình bình phương sai số so với nhãn 0 hoặc 1.

| Sai số, càng thấp càng tốt | Baseline | PhoBERT |
|---|---:|---:|
| ECE | 0,0540 | 0,0243 |
| Brier | 0,0456 | 0,0285 |

PhoBERT có hai sai số thấp hơn trên nguồn này. Các khoảng ít tin vẫn thiếu độ chính xác. Không dùng test để điều chỉnh điểm hoặc ngưỡng.

### 9.2. Độ bền trên dữ liệu tự tạo

Từng dòng so Macro-F1 trên cùng nhóm tin trước và sau biến đổi. Số trong ngoặc là số tin thay đổi nội dung. Mỗi phép thử độc lập, giữ nguyên nhãn nguồn.

| Biến đổi | Baseline | PhoBERT |
|---|---:|---:|
| Không dấu (244) | 93,62% → 83,57% | 98,72% → 83,67% |
| Teencode (134) | 95,32% → 94,52% | 97,63% → 98,42% |
| Chèn ký tự (424) | 95,74% → 95,74% | 96,03% → 94,77% |

Bỏ dấu gây giảm lớn nhất cho cả hai mô hình. Với teencode, mỗi mô hình chỉ đổi một nhãn. Những biến thể tự tạo có thể làm đổi nghĩa và chưa đại diện cho cách viết trên thực tế.

## 10. Kết quả khi thay đổi nguồn tin nhắn

### 10.1. Tin rác và tin lừa đảo

Nhóm so sánh ba mô hình TF-IDF ở seed 42, giữ mốc nhị phân 0,5. V3 học thêm từ 2.134 nhóm tin tiếng Việt mang nhãn ham hoặc spam. V4 bổ sung 2.899 nhóm tin tiếng Anh, kết hợp đặc trưng từ và ký tự. Hai thay đổi đồng thời về dữ liệu và đặc trưng khiến ta chưa thể quy chênh lệch cho riêng việc học thêm tiếng Anh [11].

| Macro-F1 theo nguồn | v2 | v3 | v4 |
|---|---:|---:|---:|
| 712 nhóm ham/spam | 14,83% | 85,49% | 89,49% |
| 41 nhóm ngoài nguồn | 70,29% | 64,83% | 61,97% |

Ở hàng đầu, các nhóm đánh giá tách khỏi train nhưng cùng nguồn với một phần dữ liệu học của v3 và v4. V4 bỏ sót 18/71 tin spam và báo nhầm 7/641 tin hợp lệ. V2 có một tin không có đặc trưng. Bảng dùng dự đoán từ hệ số chặn cho tin đó, còn ứng dụng từ chối suy luận.

Ở hàng thứ hai, 41 nhóm tin trích từ tài liệu công khai gồm 25 tin lừa đảo và 16 đối chứng. Cả ba mô hình phát hiện 17/25 tin dương. V2 báo nhầm 4 tin, v3 báo nhầm 6 tin và v4 báo nhầm 7 tin. Mẫu nhỏ, chọn thủ công, một số nguồn chưa xác nhận kênh SMS. Khoảng bootstrap 95% cho chênh lệch Macro-F1 v4 trừ v2 trải từ −27,35 đến +10,14 điểm phần trăm. Nhóm chưa có đủ bằng chứng khẳng định mô hình nào tốt hơn trên tin lừa đảo thực tế.

### 10.2. Phạm vi tiếng Anh

Trên 967 nhóm test UCI giữ riêng, Macro-F1 tăng từ 87,63% ở v3 lên 96,32% ở v4. Số báo nhầm giảm từ 28 xuống 3 và số bỏ sót giảm từ 13 xuống 8. Tập này đo spam tiếng Anh trong cùng nguồn UCI. Nhóm chọn hai ngưỡng cảnh báo 0,39 và 0,75 trên 967 nhóm validation khác. Chưa có phép đo độc lập cho ba mức cảnh báo mới [12].

## 11. Quyết định triển khai và giới hạn

### 11.1. Kiểm tra khi thiếu một nguồn huấn luyện

Nhóm loại lần lượt từng nguồn Việt khỏi train rồi học lại từ vựng, trọng số IDF và bộ phân loại. Mỗi lần, nhóm đo trên validation của nguồn đã loại. Trong 20 cấu hình mới, một cấu hình đạt tiêu chí lựa chọn. Cấu hình này loại 253 từ thông dụng ở nhánh từ và giảm C từ 10 xuống 5 [13].

| Macro-F1 trên validation | Công thức v4 | Ứng viên |
|---|---:|---:|
| Thiếu nguồn Việt gốc | 40,34% | 41,50% |
| Thiếu nguồn ham/spam | 64,11% | 70,22% |
| Trung bình hai hướng | 52,23% | 55,86% |
| Học chung, đo trên nguồn Việt gốc | 94,04% | 93,49% |
| Học chung, đo trên nguồn ham/spam | 88,68% | 87,98% |

Khi thiếu nguồn ham/spam, ứng viên giảm báo nhầm từ 108 xuống 68 nhưng vẫn bỏ sót 27 tin. Khi học chung, cả hai điểm validation Việt đều giảm. Các lượt lựa chọn dùng chung validation nên chưa chứng minh ứng viên cải thiện phát hiện lừa đảo ngoài nguồn. Nhóm giữ ứng viên ở giai đoạn nghiên cứu và không dùng test để điều chỉnh mô hình.

### 11.2. Phạm vi bản trình diễn 1.0.0

Ứng dụng mặc định dùng TF-IDF v2 để giải thích ngay trên CPU. Bản đầy đủ cho phép chọn PhoBERT hoặc v4 song ngữ. Bản gọn dựng lại TF-IDF v2 trong bộ nhớ, phân tích SMS tiếng Việt và kiểm tra cấu trúc URL tại máy. Hệ thống chưa phân loại từng hình thức lừa đảo.

Trên PhishVN, quy tắc URL phát hiện 276/1.686 mẫu dương tầng gold và 73/897 mẫu dương tầng silver [14]. Do đó, mức thấp chưa bảo đảm an toàn. Khi nhận dạng ảnh, người dùng cần kiểm tra lại dấu và chữ số trước khi phân tích. Chưa có tập ảnh SMS thật có bản chép để đo tỷ lệ lỗi ký tự.

## Tài liệu tham khảo và tái lập

### Nguồn bên ngoài

[1] Tran Nguyen Thai Tuan, Le Hoang Khang, Nguyen Minh Tai, Nguyen Van Thang và Mai Hoang Dinh. [Vietnamese SMS Dataset, phiên bản a90e2bd](https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_dataset/tree/a90e2bd). Giấy phép CC BY 4.0 theo nguồn. Nhóm chuẩn hóa, che định danh, loại trùng và chia lại theo nhóm.

[2] Dat Quoc Nguyen và Anh Tuan Nguyen (2020). [PhoBERT: Pre-trained language models for Vietnamese](https://aclanthology.org/2020.findings-emnlp.92/). Findings of EMNLP.

[3] Thanh Vu, Dat Quoc Nguyen, Dai Quoc Nguyen, Mark Dras và Mark Johnson (2018). [VnCoreNLP: A Vietnamese Natural Language Processing Toolkit](https://aclanthology.org/N18-5012/). NAACL, System Demonstrations.

### Bằng chứng trong kho VietShield AI

[4] docs/BASELINE_REPORT.md. Nguồn, quy tắc loại mẫu, phân bố, đối chứng và cấu hình hồi quy logistic.

[5] docs/PHOBERT_REPORT.md. Checkpoint, môi trường huấn luyện, cách chọn epoch và đo độ trễ.

[6] docs/ARCHITECTURE.md, docs/WORKSPACE.md và docs/URL_OCR.md. Luồng ứng dụng, quyền truy cập và kiểm thử OCR.

[7] dataset_pipeline/recheck.py và docs/RECHECK.json. Đối chiếu hai mô hình trên cùng mẫu, chọn ngưỡng và bootstrap theo nhóm.

[8] docs/VERIFICATION.md. Biên bản kiểm thử, cách chạy lại và các điều kiện cần xác nhận tại máy bảo vệ.

[9] docs/SMS_V2.md và docs/RECHECK_V2.json. Bản v2 và so sánh theo nhóm.

[10] docs/STUDY.md, docs/STUDY.json và docs/reliability.svg. Ba seed, các lượt sai, biểu đồ độ tin cậy và biến thể tự tạo.

[11] docs/ADAPTATION.md, docs/SMS_EXTENSION.md và docs/V4_VI.json. Nguồn, bản chia và các ma trận lỗi ở hai tập tiếng Việt.

[12] Almeida và Gómez Hidalgo (2011). [SMS Spam Collection](https://doi.org/10.24432/C5CC84), UCI, CC BY 4.0. Xem docs/BILINGUAL.md và docs/V4_FOLLOWUP.md về chia nhóm và chọn ngưỡng.

[13] Gene Diaz. [Stopwords Vietnamese](https://github.com/stopwords-iso/stopwords-vi/tree/0bf911ed74c5eb15bb6b1ca3b20f0ee390e193e1), MIT. Xem docs/TRANSFER.md và ba báo cáo validation.

[14] T. N. Vu. [PhishVN, Mendeley Data v5](https://doi.org/10.17632/b97hxbxtpd.5), CC BY 4.0. Xem docs/EXTERNAL.md về tiêu chí lọc và đánh giá URL.

## Phụ lục. Tái lập và trình diễn

### Môi trường nghiên cứu

Môi trường tham chiếu dùng Python 3.11.9, scikit-learn 1.9.1, PyTorch 2.8.0 và Transformers 4.57.3. Tệp dữ liệu và trọng số nằm ngoài Git. Mỗi bản công bố lưu mã băm để đối chiếu trước khi chạy. Tài liệu docs/EXPERIMENTS.md mô tả lệnh tái lập v2.

### Bản trình diễn gọn

Lần đầu cần Python 3.11, Node.js 24 và kết nối mạng. Tại thư mục dự án, chạy python demo.py --download rồi đợi máy chủ sẵn sàng. Lệnh tải CSV từ bản công khai đã khóa, đối chiếu SHA-256, cài các gói vào thư mục riêng và dựng giao diện.

Sau khi dừng máy chủ, chạy python demo.py --check để kiểm tra môi trường và thử suy luận. Khi trình chiếu, chạy python demo.py --offline và mở http://127.0.0.1:18080. Mỗi lần khởi động, chương trình chỉ học từ 1.357 tin train. Kết quả demo không thay thế số liệu kiểm thử từ mô hình đã lưu.

### Phân biệt hai cách chạy

| Chức năng | Bản gọn | Bản đầy đủ |
|---|---:|---:|
| Kiểm tra tin Việt | TF-IDF v2 | Chọn mô hình |
| Phân tích URL thụ động | Có | Có |
| Rà chữ từ ảnh | Không | Cần PaddleOCR |
| Lưu lịch sử và thống kê | Không | Cần PostgreSQL |
| Phân tích tin tiếng Anh | Không | Cần v4 |

Trong phiên trình diễn đầy đủ, nhóm dùng tin minh họa tự soạn, một địa chỉ IP dành cho tài liệu và ảnh tiêu đề ứng dụng. Những dữ liệu này chỉ phục vụ kiểm tra thao tác. Bản ghi và kịch bản trong kho giúp đối chiếu từng bước nếu máy trình bày thiếu tài nguyên.
