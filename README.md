# VietShield AI

[![CI](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/Coding-Hater/vietshield-ai/actions/workflows/ci.yml)

**Tin nhắn này có cần xác minh trước khi làm theo?** VietShield phân tích SMS tiếng Việt, giải thích các cụm ký tự ảnh hưởng đến điểm baseline và đưa ra khuyến nghị. Nhãn nguồn gộp **rác hoặc lừa đảo**, bao gồm cả quảng cáo.

## Demo

[Xem bản ghi trên Chrome](docs/demo/vietshield.webm) · [URL](docs/demo/url.png) · [OCR](docs/demo/ocr.png) · [PhoBERT](docs/demo/phobert.png) · [Các phiên bản](docs/demo/models.png) · [Lịch sử](docs/demo/history.png) · [Thống kê](docs/demo/dashboard.png)

![TF-IDF v2 phân tích một tin minh họa và giải thích các cụm ký tự](docs/demo/sms.png)

Ảnh và video ghi từ bản đầy đủ chạy cục bộ. Tin nhắn tự soạn, địa chỉ IP dành cho tài liệu và ảnh tiêu đề giao diện chỉ dùng để minh họa thao tác.

### Chạy thử SMS và URL

Với Python 3.11 và Node.js 24, chạy tại thư mục gốc rồi mở [demo cục bộ](http://127.0.0.1:18080).

```sh
python demo.py --download
```

Lần đầu cần Internet để cài thư viện và tải [CSV công khai CC BY 4.0](docs/DATA_CARD.md). Demo xác minh SHA-256, khôi phục bản chia v2 và huấn luyện TF-IDF trong RAM trên 1.357 tin train. Chạy được SMS và URL thụ động. [Cài bản đầy đủ](docs/SETUP.md) để dùng PostgreSQL, PaddleOCR và PhoBERT.

Nhập SMS hoặc trích chữ từ ảnh, sửa lỗi OCR, chọn **Phân tích**. Ở mức trung bình, ứng dụng đề nghị xác minh thêm. Có thể chọn PhoBERT trong **Mô hình AI** để đối chiếu. [15 câu hỏi phỏng vấn](docs/INTERVIEW.md) · [Kịch bản bảo vệ](docs/DEFENSE.md)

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

Khoảng bootstrap 95% của chênh lệch Macro-F1 ở seed 42 chứa 0. Chỉ có một nguồn SMS và một bản chia. Điểm chưa hiệu chỉnh, không suy ra xác suất lừa đảo riêng. Chưa đánh giá OCR trên ảnh thật hay độ chính xác của quy tắc URL trên bộ có nhãn.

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

**Phân công dự kiến** · A phụ trách dữ liệu, huấn luyện và đánh giá. B phụ trách ứng dụng, tích hợp và kiểm thử. Cả hai cùng rà nhãn và chuẩn bị [phần bảo vệ](docs/DEFENSE.md).
