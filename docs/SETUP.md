# Cài đặt và kiểm thử

[Hướng dẫn OCR](URL_OCR.md) · [PostgreSQL và chuyển mô hình](WORKSPACE.md) · [Kiểm chứng](VERIFICATION.md)

## Demo SMS từ bản clone sạch

Chạy `python demo.py --download` với Python 3.11 và Node.js 24. Đợi Uvicorn báo sẵn sàng rồi mở [127.0.0.1:18080](http://127.0.0.1:18080). Nếu trùng cổng, thêm `--port 18081`. Dừng bằng Ctrl+C.

Chỉ tùy chọn `--download` mới cho phép tải CSV còn thiếu từ revision cố định của [nguồn SMS](DATA_CARD.md). Có thể tự đặt tệp vào `data/external/vietnamese-sms-a90e2bd/full_dataset.csv` rồi chạy `python demo.py`. Nếu sai mã băm, chương trình dừng và giữ nguyên tệp. Pip và npm vẫn có thể cần mạng. Thư mục `.demo/` chứa môi trường riêng và giao diện đã build. Cả hai thư mục đều được Git bỏ qua.

Mỗi lần chạy, ứng dụng tạo v1 và v2 trong thư mục tạm, đối chiếu SHA-256, fit baseline trên train với C = 10, seed 42. Không nạp joblib trong chế độ này. Trang mô hình ghi số đo tham chiếu của bản nghiên cứu. Khác biệt phần cứng hoặc thư viện có thể ảnh hưởng lần fit mới. Demo tắt kết nối cơ sở dữ liệu, không kèm trọng số OCR và PhoBERT.

Kiểm tra `GET /api/v1/ready/sms` theo cookie chọn mô hình. HTTP 200 trả phiên bản và nguồn `refit` hoặc `artifact`. HTTP 503 cho biết chưa nạp xong hoặc thiếu mô hình. Phép kiểm tra không khởi động worker PhoBERT. Chọn lại mô hình để nạp khi cần. `GET /api/v1/ready` chỉ kiểm tra PostgreSQL nên trả 503 trong demo gọn.

## Đo độ trễ

Khi demo đang chạy ở cổng mặc định, mở terminal thứ hai và chạy `python benchmark_demo.py`. [Lần đo trên Windows](LATENCY.json) dùng HTTP nội bộ, mỗi lượt mở một kết nối, 5 lượt làm nóng rồi 100 lượt cho mỗi mức đồng thời. Script dừng khi có lỗi. Độ trễ tính cả gửi và nhận phản hồi, lấy phân vị theo thứ hạng làm tròn lên.

| Số luồng gửi | p50 (ms) | p95 (ms) | Lượt/giây |
|---:|---:|---:|---:|
| 1 | 13,33 | 32,74 | 54,64 |
| 8 | 89,30 | 113,51 | 87,26 |

Đây là một lần đo trên máy phát triển có tác vụ khác đang chạy, dùng lại tiêu đề giao diện ngắn, tắt lịch sử. Không suy rộng sang SMS dài, PhoBERT, OCR hoặc tải thực tế.

## Chạy bằng Docker Compose

Cần Docker với Linux containers và Docker Compose v2 trở lên. Từ thư mục gốc, sao chép `.env.example` thành `.env` rồi đặt mật khẩu riêng cho PostgreSQL.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
docker compose config --quiet
docker compose up --build --wait
```

- Giao diện trạng thái [http://localhost:8080](http://localhost:8080)
- Swagger UI [http://localhost:8080/docs](http://localhost:8080/docs)
- Kiểm tra kết nối PostgreSQL [http://localhost:8080/api/v1/ready](http://localhost:8080/api/v1/ready)

Đặt baseline đã xác minh tại `artifacts/vs-public-sms-v2-baseline/text_baseline.joblib` hoặc giữ bản cũ tại `artifacts/vs-public-sms-v1-baseline/text_baseline.joblib`. Compose gắn cả hai thư mục chỉ đọc. Khi chạy trực tiếp có thể chỉ định `VIETSHIELD_MODEL_V2_PATH` và `VIETSHIELD_MODEL_PATH` tương ứng. Khởi động lại backend sau khi đặt tệp. Phiên mới ưu tiên baseline v2 đã xác minh, dùng v1 nếu v2 chưa sẵn sàng. Phiên đã chọn mô hình cụ thể sẽ nhận HTTP 503 khi thiếu trọng số của phiên bản đó. Xem [cách huấn luyện và đối chiếu v1 với v2](SMS_V2.md).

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

Xem [bộ lệnh và kết quả kiểm chứng](VERIFICATION.md). Compose chạy migration khi khởi động. Khi chạy trực tiếp với PostgreSQL, hãy [nâng lược đồ trước Uvicorn](WORKSPACE.md). Luôn dùng database riêng cho kiểm thử tích hợp.

## Cấu trúc dự án

| Vị trí | Nội dung |
| --- | --- |
| `backend/app/` | FastAPI, endpoint trạng thái và kết nối PostgreSQL |
| `backend/migrations/` | Cấu hình, mẫu và thư mục phiên bản Alembic |
| `backend/tests/` | Pytest |
| `frontend/src/` | React, TypeScript, Tailwind CSS và Vitest |
| `dataset_pipeline/` | Công cụ thu nhận, ẩn danh, tổng hợp nhãn và chốt bản chia theo nhóm |
| `notebooks/` | Quy trình huấn luyện baseline để mở trong Google Colab |
| `docs/` | [Kiến trúc](ARCHITECTURE.md), [lộ trình 16 tuần](ROADMAP.md) và [yêu cầu](REQUIREMENTS.md) |
| `.github/workflows/` | Quy trình CI |

Làm theo [quy trình dữ liệu tin nhắn](DATASET.md) để chuẩn bị nguồn được phép sử dụng, kiểm tra ẩn danh, gán nhãn và xuất bản chia train, validation và test. [Notebook baseline](../notebooks/01_text_baseline.ipynb) cần hai tệp `manifest.json` và `dataset.csv` từ bản phát hành được phép dùng trên Colab.

[Báo cáo baseline SMS công khai](BASELINE_REPORT.md) ghi kết quả thực tế trên bản chia theo nhóm và các lệnh để chạy lại cục bộ.

[Notebook fine-tune PhoBERT](../notebooks/02_phobert_finetuning.ipynb) đọc lại đúng bản chia của baseline và tạo bảng so sánh từ kết quả thực nghiệm. [Báo cáo PhoBERT](PHOBERT_REPORT.md) ghi chỉ số test, lỗi theo nhóm, độ trễ CPU và cách tái lập lần chạy cục bộ.
