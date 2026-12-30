# VietShield AI 1.0.0

Kiểm tra SMS tiếng Việt và URL thụ động trên máy cá nhân. Màn hình kết quả ưu tiên mức cảnh báo và việc cần làm. Mở phần giải thích để xem các cụm ký tự ảnh hưởng đến điểm TF-IDF.

## Chạy tại thư mục gốc

1. Dùng Python 3.11 và Node.js 24. Chạy `python demo.py --download` khi có mạng, rồi mở http://127.0.0.1:18080.
2. Dừng bằng Ctrl+C, chạy `python demo.py --check`. Giữ nguyên thư mục dự án cùng môi trường và CSV đã chuẩn bị.
3. Khi trình bày, chạy `python demo.py --offline`. Bản này dùng TF-IDF v2, không lưu lịch sử.

Video ghi bản đầy đủ có PostgreSQL, OCR, PhoBERT và tùy chọn tiếng Anh v4. Xem `docs/SETUP.md` trong mã nguồn để chuẩn bị bản đầy đủ. Bản phát hành không gồm dữ liệu SMS và trọng số.

Nhãn dương gộp quảng cáo rác và lừa đảo. Mô hình có thể báo nhầm tin cá nhân hoặc bỏ sót thủ đoạn mới. Cần kiểm tra lại chữ OCR và xác minh qua kênh chính thức trước khi làm theo tin nhắn.
