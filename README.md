# VietShield AI

[English](README.en.md) · [![CI](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml)

**Tin nhắn này có cần xác minh trước khi làm theo?** VietShield phân tích SMS tiếng Việt, giải thích các cụm ký tự ảnh hưởng đến điểm baseline và đưa ra khuyến nghị. Nhãn nguồn gộp **rác hoặc lừa đảo**, bao gồm cả quảng cáo.

## Demo 1.0.0

[Slide bảo vệ](docs/BAO_VE.pdf) · [Kịch bản](docs/DEFENSE.md) · [Bản chạy nhanh](docs/demo/quick.png) · [SMS tiếng Anh](docs/demo/bilingual.png)

[Xem bản ghi trên Chrome](docs/demo/vietshield.webm) · [URL](docs/demo/url.png) · [OCR](docs/demo/ocr.png) · [PhoBERT](docs/demo/phobert.png) · [Các phiên bản](docs/demo/models.png) · [Lịch sử](docs/demo/history.png) · [Thống kê](docs/demo/dashboard.png)

![TF-IDF v2 phân tích một tin minh họa và giải thích các cụm ký tự](docs/demo/sms.png)

Ảnh và video ghi từ bản đầy đủ chạy cục bộ. Tin nhắn tự soạn, địa chỉ IP dành cho tài liệu và ảnh tiêu đề giao diện chỉ dùng để minh họa thao tác.

### Chạy thử SMS và URL

Với Python 3.11 và Node.js 24, chạy tại thư mục gốc rồi mở [demo cục bộ](http://127.0.0.1:18080).

```sh
python demo.py --download
```

Lần đầu cần Internet để cài thư viện và tải [CSV công khai CC BY 4.0](docs/DATA_CARD.md). Demo xác minh SHA-256, khôi phục bản chia v2 và huấn luyện TF-IDF trong RAM trên 1.357 tin train. Chạy được SMS và URL thụ động. [Cài bản đầy đủ](docs/SETUP.md) để dùng PostgreSQL, PaddleOCR và PhoBERT.

Sau khi chuẩn bị, dừng bằng Ctrl+C. Chạy `python demo.py --check` để kiểm tra, sau đó dùng `python demo.py --offline` khi trình bày.

Nhập SMS, chọn **Phân tích**. Ở mức trung bình, ứng dụng đề nghị xác minh thêm. Với bản đầy đủ, bạn có thể rà chữ nhận dạng từ ảnh và chọn PhoBERT trong **Mô hình AI** để đối chiếu.

```mermaid
flowchart LR
  UI[React] --> API[FastAPI]
  API --> OCR[PaddleOCR] -->|Người dùng rà chữ| UI
  API --> SMS[Che định danh] --> ML[TF-IDF hoặc PhoBERT]
  API --> URL[Luật URL ngoại tuyến]
  API -->|Lưu tùy chọn| DB[(PostgreSQL)]
```

## Kết quả trên 454 SMS test

Bản v2 giữ nguyên 1.942 nhóm của v1. Chọn C và epoch trên validation. FP là cảnh báo nhầm, FN là bỏ sót theo mốc phân loại 0,5.

| Mô hình v2 | Accuracy · seed 42 | Macro-F1 · seed 42 | FP / FN | Macro-F1 · 3 seed, TB ± SD |
|---|---:|---:|---:|---:|
| TF-IDF + Logistic Regression | 94,93% | 93,90% | 13 / 10 | 93,90 ± 0,00% |
| PhoBERT-base | 96,92% | 96,29% | 9 / 5 | 96,04 ± 0,44% |

Khoảng bootstrap 95% của chênh lệch Macro-F1 ở seed 42 chứa 0. Bảng này dùng một nguồn SMS và một bản chia. Điểm chưa hiệu chỉnh, không suy ra xác suất lừa đảo riêng.

## Khi đổi nguồn SMS

Giữ nguyên hai mô hình v2, loại nhóm trùng hoặc gần trùng với nguồn cũ và lấy một đại diện mỗi nhóm. [Quy trình, nguồn và ma trận lỗi](docs/EXTERNAL.md#sms)

| Tập ngoài | Nhãn dương theo nguồn | Macro-F1 TF-IDF | Macro-F1 PhoBERT |
|---|---|---:|---:|
| VI Fraud Bench · thormia (nguồn gốc mô tả do AI tạo) | Lừa đảo (166/367) | 45,49% | 75,32% |
| Vietnamese SMS Spam Detection | Spam (48/500) | 14,98% | 56,16% |

**Khả năng chuyển nguồn còn hạn chế.** PhoBERT bỏ sót 74/166 tin được nguồn thormia gán nhãn lừa đảo ở mốc 0,5. Hai nguồn ngoài chưa được thẩm định độc lập về nguồn gốc và nhãn. Không dùng kết quả nội bộ để dự báo độ chính xác thực địa.

### Học thêm từ nguồn ham/spam

[Thử nghiệm v3](docs/ADAPTATION.md) giữ riêng 500 nhóm trên, học thêm từ 2.134 nhóm khác và chọn mô hình bằng hai tập validation. Trên **712 nhóm xác nhận mới** cùng nguồn ham/spam, Macro-F1 của TF-IDF tăng từ **14,83% lên 85,49%**, PhoBERT từ **60,02% lên 87,46%**. Cả hai bản v3 bỏ sót 22/71 tin spam. Phép đo TF-IDF gồm một tin API v2 sẽ từ chối. V3 chỉ chạy ngoại tuyến.

### Thử trên SMS lừa đảo từ nguồn khác

Đã mở rộng từ 21 lên **41 nhóm** trích từ tài liệu công khai. [Đợt mới](docs/SMS_EXTENSION.md) có 11 tin lừa đảo theo nguồn và 9 đối chứng sau khi hiệu đính một lỗi nhóm phát hiện sau lần chấm đầu. Hai đợt dùng cùng ba cặp seed và ngưỡng 0,5, khóa trước khi chấm.

| Macro-F1 trung bình, v2 → v3 | [Đợt đầu, 21 nhóm](docs/MULTISEED.md) | 20 nhóm mới | Gộp 41 nhóm |
|---|---:|---:|---:|
| TF-IDF | 65,41% → 55,53% | 74,94% → 74,42% | 70,29% → 64,83% |
| PhoBERT | 68,65% → 75,99% | 64,67% → 61,53% | 66,88% → 69,23% |

PhoBERT v3 cải thiện ở đợt đầu nhưng giảm ở đợt mới. Cả hai khoảng bootstrap 95% cho chênh lệch trên nhóm mới đều chứa 0. Mẫu nhỏ, chỉ 9/20 nhóm mới được nguồn ghi rõ là SMS và chưa có hai người thẩm định nhãn độc lập. Ứng dụng giữ v2.

### Thử nghiệm song ngữ Việt – Anh

**[Thử nghiệm chuyển nguồn](docs/TRANSFER.md)** — Khi lần lượt bỏ một nguồn Việt khỏi train, Macro-F1 trung bình trên hai validation tăng từ 52,23% lên 55,86%. Ứng viên giảm báo nhầm nhưng giảm điểm trên cả hai validation Việt khi học chung. Chưa triển khai hoặc chấm test.

**[Đánh giá v4 trên tiếng Việt](docs/V4_FOLLOWUP.md)** — Macro-F1 v2 / v3 / v4 đạt 70,29% / 64,83% / 61,97% trên 41 nhóm ngoài nguồn và 14,83% / 85,49% / 89,49% trên 712 nhóm ham/spam cùng nguồn với dữ liệu học của v3 và v4. Chọn tiếng Anh trong biểu mẫu v4 để dùng ngưỡng 0,39 và 0,75 chọn trên validation UCI.

[TF-IDF v4 và phân tích lỗi](docs/BILINGUAL.md) dùng thêm SMS Spam Collection của UCI (CC BY 4.0). Macro-F1 validation của v3 → v4 đạt 93,72% → 94,04% trên Việt gốc, 87,98% → 88,68% trên Việt ham/spam và 87,12% → 94,73% trên Anh UCI. Nhãn Anh là spam. Trên [967 nhóm test UCI giữ riêng](docs/V4_TEST.json), Macro-F1 tăng từ 87,63% lên 96,32%. Có thể chọn v4 trong **Mô hình AI** khi có trọng số đã xác minh. Mặc định vẫn là v2. Kết quả này chưa chứng minh hiệu quả với lừa đảo tiếng Việt. [Thu thập cá nhân](docs/FIELD_SMS.md) đã dừng khi chưa nhận tin nào.

**Giới hạn URL.** Luật thụ động chỉ cảnh báo 349/2.583 URL phishing (13,51%) trên [PhishVN](docs/EXTERNAL.md#url). Chưa thấy dấu hiệu vẫn có thể gặp trang giả mạo. OCR chưa được đánh giá trên ảnh SMS thực tế có bản chép tay.

[Phân tích lỗi, hiệu chỉnh và độ bền](docs/STUDY.md) · [Model Card](docs/MODEL_CARD.md) · [Data Card](docs/DATA_CARD.md) · [Kiểm chứng](docs/VERIFICATION.md)

[Đánh đổi giữa báo nhầm và bỏ sót, thử nghiệm bỏ dấu](docs/DECISIONS.md) · [Đo độ trễ API](docs/SETUP.md#đo-độ-trễ)

## Docker Compose

Tại gốc repo, tạo `.env` từ `.env.example` nếu chưa có và đặt mật khẩu PostgreSQL riêng.

```powershell
docker compose config --quiet
docker compose up --build --wait
```

Mở [ứng dụng](http://localhost:8080). Bản clone dùng được chức năng URL thụ động. SMS cần [trọng số đã xác minh](docs/SMS_V2.md) ngoài Git. OCR và PhoBERT cần cài riêng. [Hướng dẫn chạy cục bộ và kiểm thử](docs/SETUP.md)

[Kiến trúc](docs/ARCHITECTURE.md) · [Lộ trình](docs/ROADMAP.md) · [Báo cáo](docs/THESIS.md) · [Word](docs/VietShield-AI.docx) · [PDF](docs/VietShield-AI.pdf)

<details>
<summary>Tài liệu học tập và kế hoạch nhóm</summary>

A phụ trách dữ liệu, huấn luyện và đánh giá. B phụ trách ứng dụng, tích hợp và kiểm thử. Đây là kế hoạch phân công. [Kịch bản bảo vệ](docs/DEFENSE.md) · [Câu hỏi ôn tập](docs/INTERVIEW.md)

</details>
