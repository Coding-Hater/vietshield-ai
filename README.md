# VietShield AI

**Tin nhắn này có cần xác minh trước khi làm theo?** VietShield phân tích SMS tiếng Việt, giải thích các cụm ký tự ảnh hưởng đến điểm baseline và đưa ra khuyến nghị. Nhãn nguồn gộp **rác hoặc lừa đảo**, bao gồm cả quảng cáo.

## Demo

[Ảnh demo thật — người thực hiện bổ sung sau khi che thông tin cá nhân]

Nhập SMS hoặc trích chữ từ ảnh, sửa lỗi OCR, chọn **Phân tích**. Ở mức trung bình, ứng dụng đề nghị xác minh thêm. Có thể chọn PhoBERT trong **Mô hình AI** để đối chiếu. [10 câu hỏi phỏng vấn](docs/INTERVIEW.md) · [Kịch bản bảo vệ](docs/DEFENSE.md)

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

## Chạy nhanh

Tại gốc repo, tạo `.env` từ `.env.example` nếu chưa có và đặt mật khẩu PostgreSQL riêng.

```powershell
docker compose config --quiet
docker compose up --build --wait
```

Mở [ứng dụng](http://localhost:8080). Bản clone dùng được chức năng URL thụ động. SMS cần [trọng số đã xác minh](docs/SMS_V2.md) ngoài Git. OCR và PhoBERT cần cài riêng. [Hướng dẫn chạy cục bộ và kiểm thử](docs/SETUP.md)

[Kiến trúc](docs/ARCHITECTURE.md) · [Lộ trình](docs/ROADMAP.md) · [Báo cáo](docs/THESIS.md) · [Word](docs/VietShield-AI.docx) · [PDF](docs/VietShield-AI.pdf)

**Phân công** — [Hai thành viên tự bổ sung phần việc thực tế].
