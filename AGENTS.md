# Hướng dẫn làm việc với VietShield AI

- Kiểm tra Git và các thay đổi hiện có trước khi sửa. Giữ các thay đổi của người dùng.
- Đọc `docs/REQUIREMENTS.md`, `docs/ARCHITECTURE.md` và `docs/ROADMAP.md` trước khi thay đổi luồng nghiệp vụ.
- Ưu tiên MVP phân tích văn bản. Giữ API dưới `/api/v1`. Dùng migration Alembic khi thay đổi lược đồ PostgreSQL.
- Giữ khóa, mật khẩu, dữ liệu thô và trọng số mô hình ngoài Git.
- Phân tích URL thụ động. Cấm gửi yêu cầu HTTP, truy vấn DNS, theo chuyển hướng hoặc mở URL do người dùng nhập.
- Tránh ghi log nội dung tin nhắn, URL thô và ảnh. Tài liệu hóa nguồn, quyền sử dụng và cách ẩn danh dữ liệu nghiên cứu.
- Chỉ báo cáo kết quả đo thực tế. Lưu phiên bản dữ liệu, phương pháp chia tập, cấu hình và seed.
- Viết hướng dẫn và giải thích thuật toán bằng tiếng Việt. Dùng tên trong mã nguồn theo quy ước của Python và TypeScript.
- Chạy các kiểm tra trong README liên quan đến thay đổi. Ghi rõ kiểm tra nào bị môi trường chặn.
