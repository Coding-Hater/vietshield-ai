# VietShield AI

Đồ án nghiên cứu và xây dựng hệ thống phát hiện, phân tích và cảnh báo lừa đảo trực tuyến tiếng Việt bằng trí tuệ nhân tạo. Nhóm gồm hai sinh viên AI, thời gian thực hiện 16 tuần.

MVP hiện phân tích SMS tiếng Việt bằng baseline đã huấn luyện, hiển thị điểm cho nhãn gộp **rác hoặc lừa đảo**, mức rủi ro, các cụm ký tự có ảnh hưởng và khuyến nghị. Xem [hướng dẫn MVP](docs/MVP.md) và [yêu cầu và trạng thái](docs/REQUIREMENTS.md).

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

Đặt artifact baseline đã xác minh tại `artifacts/vs-public-sms-v1-baseline/text_baseline.joblib`. Compose gắn thư mục artifact ở chế độ chỉ đọc. FastAPI cũng tìm tệp này khi chạy trực tiếp và có thể nhận đường dẫn đến cùng artifact qua `VIETSHIELD_MODEL_PATH`. Khởi động lại backend sau khi đặt tệp. API phân tích trả HTTP 503 nếu artifact không dùng được.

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

Bài kiểm thử mô hình thật cần artifact ở đường dẫn mặc định và `data/releases/vs-public-sms-v1/dataset.csv`. Git loại các tệp này khỏi repository. CI kiểm tra nhánh thiếu mô hình kể cả khi checkout không chứa artifact.

Dùng Python trong môi trường ảo đã tạo. Có thể chạy Alembic trong stack Compose bằng `docker compose exec backend python -m alembic upgrade head`. Giai đoạn nền tảng chưa cần bảng nghiệp vụ. GitHub Actions cấu hình các job backend, frontend và kiểm tra toàn bộ stack qua nginx.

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
