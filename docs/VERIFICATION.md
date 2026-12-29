# Biên bản kiểm chứng VietShield AI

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

[RECHECK.json](RECHECK.json) là stdout JSON của [recheck.py](../dataset_pipeline/recheck.py) cho v1. Hai lần chạy đã cho cùng nội dung JSON. Đã kiểm tra SHA-256 của CSV, các tệp mô hình và bộ tách từ. Ma trận trên 454 mẫu test khớp báo cáo huấn luyện. Nhãn dương gộp **rác hoặc lừa đảo**.

| Mô hình v1 | TN / FP / FN / TP | Accuracy | Macro-F1 |
|---|---|---:|---:|
| TF-IDF + Logistic Regression | 309 / 13 / 10 / 122 | 94,93% | 93,90% |
| PhoBERT-base | 314 / 8 / 6 / 126 | 96,92% | 96,28% |

Hàng của ma trận là nhãn thật, cột là dự đoán, thứ tự hợp lệ rồi rác hoặc lừa đảo. `paired_correctness` lần lượt đếm cả hai sai, chỉ PhoBERT đúng, chỉ baseline đúng, cả hai đúng. Khoảng bootstrap 95% cho chênh lệch Macro-F1 (PhoBERT trừ baseline) là **−0,58 đến +5,80 điểm phần trăm**. Lấy lại mẫu 10.000 lần theo nhóm, seed 42, giữ cặp dự đoán trên từng SMS. Khoảng chứa 0 nên chưa thể khẳng định ưu thế ổn định.

### Tái lập

Chạy từ gốc repo sau khi chuẩn bị môi trường theo [README](../README.md), [PhoBERT](PHOBERT_REPORT.md) và [OCR](URL_OCR.md). Dữ liệu và trọng số nằm ngoài Git. Cần đúng bản phát hành, cả hai báo cáo metrics và các tệp khớp [snapshot v1](../backend/app/releases_v1.json). Nếu thiếu tệp, dừng đối chiếu và giữ nguyên biên bản đã công bố.

```powershell
$env:VIETSHIELD_PHOBERT_PYTHON = (Resolve-Path artifacts/.phobert-env/Scripts/python.exe).Path
.\backend\.venv\Scripts\python -m dataset_pipeline.recheck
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

Đọc số ca bị bỏ qua khi máy thiếu mô hình hoặc biến môi trường. Kiểm tra OCR dùng ảnh chữ dựng trong test, chỉ xác nhận đường chạy. Chưa có tập ảnh thật để đo CER. Phân tích URL chỉ kiểm tra chuỗi và chưa có số đo trên bộ URL gán nhãn. Không dùng kết quả kiểm thử phần mềm để suy ra độ chính xác phát hiện lừa đảo ngoài thực tế.
