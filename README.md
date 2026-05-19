# 📥 YouTube Premium Downloader & MP3 Converter

Một ứng dụng máy tính (Desktop App) cao cấp, mượt mà và trực quan được phát triển bằng ngôn ngữ **Python**, kết hợp thư viện giao diện hiện đại **CustomTkinter**, nhân tải mạnh mẽ **yt-dlp** và thư viện xử lý âm thanh **static-ffmpeg**. 

Ứng dụng cho phép tải video chất lượng cao (lên tới 4K) và tách nhạc MP3 320kbps sắc nét chỉ với một cú click chuột, được tối ưu hóa hoàn toàn cho trải nghiệm người dùng cuối.

---

## ✨ Tính năng Nổi bật (Core Features)

*   🎨 **Giao diện Slate-Indigo Sang trọng**: Thiết kế giao diện tối (Dark Mode) hiện đại, lấy cảm hứng từ phong cách Glassmorphism và tối ưu mật độ hiển thị dữ liệu trực quan.
*   ⚡ **Tách nhạc MP3 Đỉnh cao (Gắn kèm Ảnh bìa & Tag)**: 
    *   Tự động tải về Thumbnail của video chất lượng cao và nhúng trực tiếp làm **ảnh bìa Album (Album Art)** của tệp MP3.
    *   Tự động ghi thẻ ID3 Metadata (Tên bài hát, Nghệ sĩ/Tên kênh) giúp hiển thị chuyên nghiệp trên mọi thiết bị nghe nhạc hay điện thoại di động (giống như nhạc tải từ Spotify).
*   📋 **Tự động Nhận diện và Dán Link (Auto-Clipboard Detection)**: 
    *   Khi bạn sao chép (Copy) đường dẫn YouTube từ trình duyệt và quay lại ứng dụng, liên kết sẽ **tự động được điền** vào ô nhập liệu mà không cần thao tác dán thủ công.
*   🍪 **Tải Video Giới hạn bằng Cookie (Bypass Restrictions)**: 
    *   Hỗ trợ trích xuất cookie phiên đăng nhập từ các trình duyệt phổ biến như **Chrome, Edge, Firefox, Brave, Opera** để tải các video bị giới hạn độ tuổi, video riêng tư, hoặc **Video Hội viên (Members-Only)** mà bạn có quyền truy cập.
*   🧵 **Đa luồng Độc lập (Multi-threaded Async)**: 
    *   Tách biệt hoàn toàn tiến trình phân tích liên kết và tải xuống chạy ngầm, đảm bảo giao diện đồ họa (UI) luôn hoạt động mượt mà 60fps, không bao giờ bị đơ hay hiện trạng thái "Not Responding".
*   📦 **Phiên bản độc lập (.EXE) không phụ thuộc**: 
    *   Được đóng gói thành một tệp thực thi duy nhất **`YouTubeDownloader.exe`**, không yêu cầu cài đặt Python hay bất kỳ thư viện đi kèm nào trên máy người dùng.

---

## 📂 Cấu trúc Dự án (Project Architecture)

*   `app.py`: File chạy chính điều khiển giao diện đồ họa CustomTkinter, quản lý luồng bất đồng bộ và bắt sự kiện người dùng (Auto-clipboard, cập nhật tiến trình UI).
*   `downloader.py`: Nhân tải cốt lõi, tích hợp `yt-dlp` để cào siêu dữ liệu (metadata), phân tích các định dạng âm thanh/hình ảnh động và quản lý tiến trình ghi ghép tệp bằng FFmpeg.
*   `run.bat`: Trình khởi chạy thông minh của Windows, tự động khởi tạo môi trường ảo Python (`venv`), cập nhật các thư viện phiên bản mới nhất và khởi chạy ứng dụng.
*   `requirements.txt`: Danh sách các thư viện phụ thuộc của dự án được định cấu hình phiên bản chuẩn xác.

---

## 🛠️ Hướng dẫn Khởi chạy & Đóng gói

### 1. Khởi chạy bằng Môi trường Phát triển (Development Mode)
Để khởi chạy ứng dụng trực tiếp bằng mã nguồn:
1. Tải và cài đặt **Python 3.10+** (đảm bảo tích chọn *Add Python to PATH* khi cài đặt).
2. Click đúp vào tệp **`run.bat`** ở thư mục gốc. 
   *   *Hệ thống sẽ tự động tạo môi trường ảo `venv`, cài đặt đầy đủ các thư viện và mở ứng dụng lên.*

### 2. Đóng gói thành tệp chạy độc lập (`.EXE` Production Mode)
Nếu bạn muốn đóng gói mã nguồn thành tệp `.exe` để chia sẻ cho bạn bè sử dụng:
1. Mở cửa sổ Terminal (PowerShell hoặc CMD) tại thư mục dự án.
2. Chạy lệnh sau:
   ```powershell
   .\venv\Scripts\pyinstaller.exe --noconfirm --onefile --windowed --add-data "venv/Lib/site-packages/customtkinter;customtkinter/" --name="YouTubeDownloader" app.py
   ```
3. Sau khi chạy xong, tệp thành phẩm **`YouTubeDownloader.exe`** sẽ nằm trong thư mục **`dist/`**. Bạn chỉ cần gửi tệp này cho người dùng khác là họ có thể chạy ngay!

---

## 🔄 Hướng dẫn Bảo trì lâu dài (Maintenance Guide)

YouTube cập nhật thuật toán cản trở các công cụ tải video rất thường xuyên (2-3 tháng một lần). Khi bạn gặp trường hợp một số video không phân tích được link:
1. Bạn không cần sửa code! Chỉ cần click đúp vào file **`run.bat`** để kích hoạt cập nhật tự động nhân tải `yt-dlp` lên phiên bản mới nhất từ máy chủ Python (pip).
2. Chạy lại lệnh đóng gói ở phần trên để tạo ra file `.exe` mới được sửa lỗi trong vòng 10 giây!

---

## 📜 Giấy phép & Bản quyền (License)

Dự án được phân phối phi thương mại, phát triển nhằm mục đích cá nhân và phục vụ học tập/xây dựng danh mục sản phẩm sáng tạo (Portfolio). Vui lòng tôn trọng bản quyền sở hữu trí tuệ của các nhà sáng tạo nội dung trên YouTube khi tải xuống tài nguyên.

---
*Phát triển và thiết kế với sự hỗ trợ từ Google Antigravity Agent.*
