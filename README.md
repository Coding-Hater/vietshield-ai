# VietShield AI

Đồ án nghiên cứu và xây dựng hệ thống phát hiện, phân tích và cảnh báo lừa đảo trực tuyến tiếng Việt bằng trí tuệ nhân tạo. Nhóm gồm hai sinh viên AI, thời gian thực hiện 16 tuần.

MVP hiện phân tích SMS tiếng Việt bằng baseline đã huấn luyện, hiển thị điểm cho nhãn gộp **rác hoặc lừa đảo**, mức rủi ro, các cụm ký tự có ảnh hưởng và khuyến nghị. Xem [hướng dẫn MVP](docs/MVP.md) và [yêu cầu và trạng thái](docs/REQUIREMENTS.md).

Tuần 11–12 bổ sung kiểm tra URL thụ động và trích chữ PNG/JPEG bằng PaddleOCR để rà soát trước khi phân tích. Xem [cài đặt OCR, kiểm thử và giới hạn tiếng Việt](docs/URL_OCR.md). Cần tải trước hai mô hình để dùng OCR. Bản Compose mặc định chưa cài PaddleOCR.

Tuần 13–14 bổ sung [lịch sử, thống kê và chuyển phiên bản AI](docs/WORKSPACE.md). Lịch sử tắt mặc định. Bật lưu để xem kết quả riêng của trình duyệt trong 30 ngày. Xem hướng dẫn liên kết để cấu hình PostgreSQL và PhoBERT khi chạy trực tiếp.

## Hồ sơ bảo vệ

- [Báo cáo tốt nghiệp](docs/THESIS.md) và [bản Word chỉnh sửa được](docs/VietShield-AI.docx)
- [Kịch bản 12 phút cho hai người và câu hỏi phản biện](docs/DEFENSE.md)
- [Biên bản kiểm thử, quy trình tái lập và giới hạn triển khai](docs/VERIFICATION.md)

Trước khi trình diễn, làm theo hướng dẫn trong kịch bản và chạy `python check_demo.py` tại backend bằng môi trường ảo. Trạng thái kết nối PostgreSQL trên giao diện chỉ kiểm tra kết nối, chưa xác minh đủ các mô hình.

## Chạy bằng Docker Compose

Cần Docker với Linux containers và Docker Compose v2 trở lên. Từ thư mục gốc, sao chép `.env.example` thành `.env` rồi đặt mật khẩu riêng cho PostgreSQL.

```powershell
Copy-Item .env.example .env
notepad .env
docker compose config --quiet
docker compose up --build --wait
```

- Giao diện trạng thái [http://localhost:8080](http://localhost:8080)
- Swagger UI [http://localhost:8080/docs](http://localhost:8080/docs)
- Kiểm tra kết nối PostgreSQL [http://localhost:8080/api/v1/ready](http://localhost:8080/api/v1/ready)

Đặt baseline đã xác minh tại `artifacts/vs-public-sms-v2-baseline/text_baseline.joblib` hoặc giữ bản cũ tại `artifacts/vs-public-sms-v1-baseline/text_baseline.joblib`. Compose gắn cả hai thư mục chỉ đọc. Khi chạy trực tiếp có thể chỉ định `VIETSHIELD_MODEL_V2_PATH` và `VIETSHIELD_MODEL_PATH` tương ứng. Khởi động lại backend sau khi đặt tệp. Phiên mới ưu tiên baseline v2 đã xác minh, dùng v1 nếu v2 chưa sẵn sàng. Phiên đã chọn mô hình cụ thể sẽ nhận HTTP 503 khi thiếu trọng số của phiên bản đó. Xem [cách huấn luyện và đối chiếu v1 với v2](docs/SMS_V2.md).

Chạy `docker compose logs backend db` nếu backend chưa sẵn sàng. Dừng bằng `docker compose down`. Volume PostgreSQL được giữ lại giữa các lần chạy. Nếu thay thông tin xác thực sau khi volume đã khởi tạo, hãy cập nhật tài khoản trong PostgreSQL trước khi khởi động lại ứng dụng với cấu hình mới.

## Phát triển ngoài Docker

Cần Python 3.11 và Node.js 24. Mở hai cửa sổ PowerShell từ thư mục gốc.

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

```powershell
Set-Location frontend
npm ci
npm run dev
```

Mở [http://localhost:5173](http://localhost:5173). Vite chuyển tiếp API và Swagger UI tới FastAPI tại cổng 8000. Khi chỉ chạy backend, mở [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Nếu cổng 8000 đã được sử dụng, chạy Uvicorn với `--port 8001` và đặt `$env:VIETSHIELD_API_ORIGIN = 'http://127.0.0.1:8001'` trong cửa sổ frontend trước khi chạy `npm run dev`.

Để bật kết nối PostgreSQL cho backend chạy trực tiếp, đặt `POSTGRES_PASSWORD` trong môi trường của tiến trình chạy Uvicorn. Các giá trị mặc định là `127.0.0.1:5432` và `vietshield` cho tên database và người dùng. Có thể thay chúng lần lượt bằng `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB` và `POSTGRES_USER`. Khi thiếu mật khẩu, API vẫn chạy và endpoint readiness trả về HTTP 503 với `database: not_configured`.

## Kiểm thử

| Thư mục | Lệnh | Phạm vi |
| --- | --- | --- |
| `backend/` | `python -m pytest -q` | API, các nhánh readiness và phản hồi khi kết nối lỗi |
| `backend/` | `python -m alembic upgrade head` | Kiểm tra cấu hình Alembic trên PostgreSQL đã thiết lập |
| `backend/` | `$env:RUN_POSTGRES_TESTS = '1'` rồi `python -m pytest -q` | Bật thêm kiểm thử tích hợp với PostgreSQL |
| `frontend/` | `npm test` | Trạng thái API, phản hồi HTTP 503, mất kết nối và thao tác thử lại |
| `frontend/` | `npm run build` | Kiểm tra kiểu TypeScript và build Vite |

Bài kiểm thử mô hình thật cần artifact và CSV tương ứng tại `data/releases/vs-public-sms-v1/dataset.csv` hoặc `data/releases/vs-public-sms-v2/dataset.csv`. Kiểm thử chuyển đủ bốn mô hình cần cả hai phiên bản. Git loại các tệp này khỏi repository. CI kiểm tra nhánh thiếu mô hình kể cả khi checkout không chứa artifact.

Dùng Python trong môi trường ảo đã tạo. Compose chạy migration trước khi khởi động API. Nếu chạy trực tiếp với PostgreSQL, chạy `python -m alembic upgrade head` trong backend trước Uvicorn. Chỉ chạy kiểm thử tích hợp trên database kiểm thử riêng. GitHub Actions cấu hình các job backend, frontend và kiểm tra toàn bộ stack qua nginx.

## Cấu trúc dự án

| Vị trí | Nội dung |
| --- | --- |
| `backend/app/` | FastAPI, endpoint trạng thái và kết nối PostgreSQL |
| `backend/migrations/` | Cấu hình, mẫu và thư mục phiên bản Alembic |
| `backend/tests/` | Pytest |
| `frontend/src/` | React, TypeScript, Tailwind CSS và Vitest |
| `dataset_pipeline/` | Công cụ thu nhận, ẩn danh, tổng hợp nhãn và chốt bản chia theo nhóm |
| `notebooks/` | Quy trình huấn luyện baseline để mở trong Google Colab |
| `docs/` | [Kiến trúc](docs/ARCHITECTURE.md), [lộ trình 16 tuần](docs/ROADMAP.md) và [yêu cầu](docs/REQUIREMENTS.md) |
| `.github/workflows/` | Quy trình CI |

Làm theo [quy trình dữ liệu tin nhắn](docs/DATASET.md) để chuẩn bị nguồn được phép sử dụng, kiểm tra ẩn danh, gán nhãn và xuất bản chia train, validation và test. [Notebook baseline](notebooks/01_text_baseline.ipynb) cần hai tệp `manifest.json` và `dataset.csv` từ bản phát hành được phép dùng trên Colab.

[Báo cáo baseline SMS công khai](docs/BASELINE_REPORT.md) ghi kết quả thực tế trên bản chia theo nhóm và các lệnh để chạy lại cục bộ.

[Notebook fine-tune PhoBERT](notebooks/02_phobert_finetuning.ipynb) đọc lại đúng bản chia của baseline và tạo bảng so sánh từ kết quả thực nghiệm. [Báo cáo PhoBERT](docs/PHOBERT_REPORT.md) ghi chỉ số test, lỗi theo nhóm, độ trễ CPU và cách tái lập lần chạy cục bộ.
