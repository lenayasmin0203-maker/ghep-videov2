# Ghép Video - Hướng dẫn

## A. Tạo file cài đặt (làm một lần)

1. Đăng ký / đăng nhập https://github.com (miễn phí).
2. Bấm **+** góc trên phải > **New repository**. Tên: `ghep-video`, chọn **Public**, tick **Add a README file**, bấm **Create repository**.
   (Public: người khác xem được mã, nhưng tính năng tự cập nhật mới hoạt động.)
3. Giải nén file `GhepVideo-source.zip`, mở thư mục vừa giải nén.
4. Trên trang kho: **Add file > Upload files**. Chọn TẤT CẢ bên trong thư mục (kể cả thư mục `app` và `.github`) rồi kéo thả vào. Bấm **Commit changes**.
5. Mở tab **Actions**. Chờ dòng "Tạo bộ cài Windows" chuyển sang dấu tích xanh (khoảng 5-15 phút).
   - Nếu tab Actions không có gì: thư mục `.github` chưa lên. Bấm **Add file > Create new file**, gõ tên `.github/workflows/build.yml`, dán nội dung file `build.yml` vào, **Commit changes**.
   - Nếu dấu X đỏ: bấm vào, chụp màn hình phần báo lỗi và gửi lại để sửa.
6. Về trang chính của kho > mục **Releases** > tải `GhepVideo-Setup-....exe`.
7. Chạy file đó. Nếu Windows hiện "Windows protected your PC" (do file chưa ký số): **More info > Run anyway**.

Nên cập nhật driver NVIDIA trước (qua GeForce Experience / NVIDIA App hoặc nvidia.com). Driver cũ thì app vẫn chạy nhưng dùng card Intel hoặc CPU.

## B. Cách dùng

1. **Thêm thư mục** hoặc kéo thả video vào cửa sổ. Dùng ▲ ▼ để đổi thứ tự.
2. Chọn số clip mỗi video, cắt đầu/đuôi, âm thanh, logo, chữ.
3. Tab **Xem trước**: kéo logo và chữ đến đúng chỗ.
4. **Lưu preset** để lần sau chọn lại.
5. **Ghép & xuất**, theo dõi ở **Hàng đợi**.

Ghi chú:
- "Dừng" sẽ làm lại video đang dở từ đầu khi bấm "Chạy / tiếp tục".
- Máy lag hoặc có video lỗi khi chạy song song 4: giảm xuống 2.
- Có lỗi: **Cài đặt > Sao chép báo cáo** rồi gửi lại.
