import os
import sys
import threading
import requests
import io
from PIL import Image, ImageTk, ImageDraw
import customtkinter as ctk
from tkinter import filedialog, messagebox

# Import core downloader engine
from downloader import get_video_info, download_media, init_ffmpeg

# Configure CustomTkinter
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class YouTubeDownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configure Window
        self.title("Personal YouTube Downloader")
        self.geometry("780x640")
        self.minsize(780, 640)
        self.resizable(True, True)
        
        # Set up variables
        self.video_data = None
        self.download_thread = None
        self.is_analyzing = False
        self.is_downloading = False
        
        # Get default downloads folder
        self.default_dir = os.path.join(os.path.expanduser('~'), 'Downloads')
        if not os.path.exists(self.default_dir):
            self.default_dir = os.path.expanduser('~')
            
        self.save_path_var = ctk.StringVar(value=self.default_dir)
        self.format_var = ctk.StringVar(value="video") # 'video' or 'audio'
        
        # Create base UI layout
        self.create_widgets()
        
        # Bind focus event for automatic clipboard detection
        self.bind("<FocusIn>", self.on_window_focus)
        
        # Initialize FFmpeg in a background thread to prevent startup lag
        threading.Thread(target=init_ffmpeg, daemon=True).start()

    def on_window_focus(self, event):
        """Automatically checks the clipboard and pastes YouTube links on app focus."""
        # Only trigger focus event for the main window, not nested child widgets
        if event.widget != self:
            return
        if self.is_downloading or self.is_analyzing:
            return
            
        try:
            clipboard_content = self.clipboard_get().strip()
            # Verify if clipboard has a YouTube link and it's not already pasted
            if clipboard_content.startswith(("https://www.youtube.com", "https://youtu.be", "http://www.youtube.com", "http://youtu.be")):
                current_url = self.url_entry.get().strip()
                if clipboard_content != current_url:
                    self.url_entry.delete(0, ctk.END)
                    self.url_entry.insert(0, clipboard_content)
                    self.status_label.configure(
                        text="Đã phát hiện và tự động dán liên kết YouTube mới từ Clipboard!",
                        text_color="#38BDF8"
                    )
        except Exception:
            pass

    def create_widgets(self):
        # Configure Grid layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1) # Main content frame expands

        # ==================== HEADER PANEL ====================
        self.header_frame = ctk.CTkFrame(self, height=70, corner_radius=0, fg_color="#0F172A")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        self.header_frame.grid_propagate(False)
        self.header_frame.grid_columnconfigure(0, weight=1)
        
        header_title = ctk.CTkLabel(
            self.header_frame, 
            text="📥 YouTube Premium Downloader", 
            font=ctk.CTkFont(family="Segoe UI", size=24, weight="bold"),
            text_color="#F8FAFC"
        )
        header_title.grid(row=0, column=0, pady=18)

        # ==================== MAIN CONTENT CONTAINER ====================
        self.main_container = ctk.CTkScrollableFrame(self, fg_color="#090D16", corner_radius=0)
        self.main_container.grid(row=1, column=0, sticky="nsew", padx=0, pady=0)
        self.main_container.grid_columnconfigure(0, weight=1)

        # 1. URL Input Block (Glassmorphic look)
        self.url_frame = ctk.CTkFrame(self.main_container, fg_color="#1E293B", border_color="#334155", border_width=1)
        self.url_frame.grid(row=0, column=0, sticky="ew", padx=25, pady=(20, 10))
        self.url_frame.grid_columnconfigure(0, weight=1)
        
        url_label = ctk.CTkLabel(
            self.url_frame, 
            text="Nhập đường dẫn Video YouTube của bạn:", 
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color="#94A3B8"
        )
        url_label.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))
        
        # URL Input & Analysis Wrapper
        url_input_wrapper = ctk.CTkFrame(self.url_frame, fg_color="transparent")
        url_input_wrapper.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 20))
        url_input_wrapper.grid_columnconfigure(0, weight=1)
        
        self.url_entry = ctk.CTkEntry(
            url_input_wrapper,
            placeholder_text="https://www.youtube.com/watch?v=...",
            font=ctk.CTkFont(family="Segoe UI", size=14),
            height=40,
            fg_color="#0F172A",
            border_color="#475569",
            text_color="#F1F5F9"
        )
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        self.analyze_btn = ctk.CTkButton(
            url_input_wrapper,
            text="Phân tích Link",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            height=40,
            width=120,
            fg_color="#6366F1",
            hover_color="#4F46E5",
            command=self.start_url_analysis
        )
        self.analyze_btn.grid(row=0, column=1)

        # 2. Preview Panel (Initially Empty / Hidden UI)
        self.preview_frame = ctk.CTkFrame(self.main_container, fg_color="#1E293B", border_color="#334155", border_width=1)
        self.preview_frame.grid(row=1, column=0, sticky="ew", padx=25, pady=10)
        self.preview_frame.grid_columnconfigure(1, weight=1)
        
        # Default placeholder thumbnail
        self.placeholder_img = self.create_placeholder_image()
        self.thumbnail_ctk_img = ctk.CTkImage(light_image=self.placeholder_img, dark_image=self.placeholder_img, size=(240, 135))
        
        self.thumbnail_label = ctk.CTkLabel(self.preview_frame, image=self.thumbnail_ctk_img, text="")
        self.thumbnail_label.grid(row=0, column=0, padx=20, pady=20, rowspan=4)
        
        # Video Metadata fields
        self.title_label = ctk.CTkLabel(
            self.preview_frame, 
            text="Chưa có video nào được chọn", 
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            text_color="#F1F5F9",
            justify="left",
            wraplength=400
        )
        self.title_label.grid(row=0, column=1, sticky="w", padx=(0, 20), pady=(20, 5))
        
        self.channel_label = ctk.CTkLabel(
            self.preview_frame, 
            text="Kênh: --", 
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#94A3B8"
        )
        self.channel_label.grid(row=1, column=1, sticky="w", padx=(0, 20), pady=2)
        
        self.duration_label = ctk.CTkLabel(
            self.preview_frame, 
            text="Thời lượng: --", 
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#94A3B8"
        )
        self.duration_label.grid(row=2, column=1, sticky="w", padx=(0, 20), pady=2)
        
        self.views_label = ctk.CTkLabel(
            self.preview_frame, 
            text="Lượt xem: --", 
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color="#94A3B8"
        )
        self.views_label.grid(row=3, column=1, sticky="w", padx=(0, 20), pady=(2, 20))

        # 3. Settings Options & Save Folder Panel
        self.settings_frame = ctk.CTkFrame(self.main_container, fg_color="#1E293B", border_color="#334155", border_width=1)
        self.settings_frame.grid(row=2, column=0, sticky="ew", padx=25, pady=10)
        self.settings_frame.grid_columnconfigure(1, weight=1)
        
        # Save folder row
        path_label = ctk.CTkLabel(
            self.settings_frame,
            text="Nơi lưu trữ file:",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color="#94A3B8"
        )
        path_label.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))
        
        path_wrapper = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        path_wrapper.grid(row=1, column=0, columnspan=3, sticky="ew", padx=20, pady=(0, 15))
        path_wrapper.grid_columnconfigure(0, weight=1)
        
        self.path_entry = ctk.CTkEntry(
            path_wrapper,
            textvariable=self.save_path_var,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            height=35,
            fg_color="#0F172A",
            border_color="#475569",
            text_color="#E2E8F0"
        )
        self.path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        self.browse_btn = ctk.CTkButton(
            path_wrapper,
            text="Chọn Thư Mục",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=35,
            fg_color="#475569",
            hover_color="#334155",
            command=self.browse_directory
        )
        self.browse_btn.grid(row=0, column=1)
        
        # Option toggles row (Format: Video/Audio, Quality, and Cookie Browser)
        options_wrapper = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        options_wrapper.grid(row=2, column=0, columnspan=3, sticky="ew", padx=20, pady=(0, 20))
        options_wrapper.grid_columnconfigure(0, weight=1)
        options_wrapper.grid_columnconfigure(1, weight=1)
        options_wrapper.grid_columnconfigure(2, weight=1)
        
        # Format selector using a premium CTkSegmentedButton
        format_label = ctk.CTkLabel(
            options_wrapper,
            text="Định dạng tải về:",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#94A3B8"
        )
        format_label.grid(row=0, column=0, sticky="w", pady=(0, 5))
        
        self.format_btn = ctk.CTkSegmentedButton(
            options_wrapper,
            values=["Video (MP4)", "Âm thanh (MP3)"],
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=35,
            selected_color="#6366F1",
            selected_hover_color="#4F46E5",
            command=self.on_format_changed
        )
        self.format_btn.grid(row=1, column=0, sticky="w", padx=(0, 20))
        self.format_btn.set("Video (MP4)")
        
        # Quality Selector Option Menu
        quality_label = ctk.CTkLabel(
            options_wrapper,
            text="Chất lượng / Độ phân giải:",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#94A3B8"
        )
        quality_label.grid(row=0, column=1, sticky="w", pady=(0, 5))
        
        self.quality_menu = ctk.CTkOptionMenu(
            options_wrapper,
            values=["Nhấn Phân Tích trước"],
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=35,
            fg_color="#334155",
            button_color="#475569",
            button_hover_color="#334155",
            dropdown_fg_color="#1E293B",
            dropdown_hover_color="#4F46E5"
        )
        self.quality_menu.grid(row=1, column=1, sticky="ew")

        # Cookie Browser Option Menu
        cookie_label = ctk.CTkLabel(
            options_wrapper,
            text="Lấy Cookie từ trình duyệt:",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#94A3B8"
        )
        cookie_label.grid(row=0, column=2, sticky="w", pady=(0, 5))
        
        self.cookie_menu = ctk.CTkOptionMenu(
            options_wrapper,
            values=["Không dùng", "Chrome", "Edge", "Firefox", "Brave", "Opera"],
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            height=35,
            fg_color="#334155",
            button_color="#475569",
            button_hover_color="#334155",
            dropdown_fg_color="#1E293B",
            dropdown_hover_color="#4F46E5"
        )
        self.cookie_menu.grid(row=1, column=2, sticky="ew", padx=(20, 0))

        # 4. Progress and Status Monitor Card
        self.progress_frame = ctk.CTkFrame(self.main_container, fg_color="#1E293B", border_color="#334155", border_width=1)
        self.progress_frame.grid(row=3, column=0, sticky="ew", padx=25, pady=10)
        self.progress_frame.grid_columnconfigure(0, weight=1)
        
        # Status Label
        self.status_label = ctk.CTkLabel(
            self.progress_frame,
            text="Sẵn sàng thực hiện",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            text_color="#38BDF8"
        )
        self.status_label.grid(row=0, column=0, sticky="w", padx=20, pady=(15, 5))
        
        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, height=10, progress_color="#6366F1", fg_color="#0F172A")
        self.progress_bar.grid(row=1, column=0, sticky="ew", padx=20, pady=(5, 10))
        self.progress_bar.set(0)
        
        # Sub-status labels (Speed, ETA, filename)
        sub_status_wrapper = ctk.CTkFrame(self.progress_frame, fg_color="transparent")
        sub_status_wrapper.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 15))
        sub_status_wrapper.grid_columnconfigure(0, weight=1)
        sub_status_wrapper.grid_columnconfigure(1, weight=1)
        
        self.speed_label = ctk.CTkLabel(
            sub_status_wrapper,
            text="Tốc độ: 0.0 B/s",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#94A3B8",
            anchor="w"
        )
        self.speed_label.grid(row=0, column=0, sticky="w")
        
        self.eta_label = ctk.CTkLabel(
            sub_status_wrapper,
            text="Thời gian còn lại: --",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color="#94A3B8",
            anchor="e"
        )
        self.eta_label.grid(row=0, column=1, sticky="e")

        # ==================== ACTIONS PANEL (Footer) ====================
        self.action_frame = ctk.CTkFrame(self, height=75, corner_radius=0, fg_color="#0F172A")
        self.action_frame.grid(row=2, column=0, sticky="ew", padx=0, pady=0)
        self.action_frame.grid_propagate(False)
        self.action_frame.grid_columnconfigure(0, weight=1)
        self.action_frame.grid_columnconfigure(1, weight=1)
        
        self.download_btn = ctk.CTkButton(
            self.action_frame,
            text="TẢI XUỐNG NGAY",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            height=45,
            fg_color="#10B981", # Green accent for high action contrast
            hover_color="#059669",
            state="disabled", # Disabled until analyze completes
            command=self.start_download_process
        )
        self.download_btn.grid(row=0, column=0, padx=(30, 10), pady=15, sticky="ew")
        
        self.open_folder_btn = ctk.CTkButton(
            self.action_frame,
            text="MỞ THƯ MỤC LƯU",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            height=45,
            fg_color="#475569",
            hover_color="#334155",
            command=self.open_destination_folder
        )
        self.open_folder_btn.grid(row=0, column=1, padx=(10, 30), pady=15, sticky="ew")

    # ==================== HELPER METHDS & DESIGN FUNCTIONS ====================
    
    def create_placeholder_image(self):
        """Creates a beautiful placeholder solid thumbnail using PIL."""
        img = Image.new('RGB', (240, 135), color='#0F172A')
        d = ImageDraw.Draw(img)
        # Draw simple stylized border
        d.rectangle([(0, 0), (239, 134)], outline='#1E293B', width=2)
        # Draw soft lines resembling media play symbol
        d.polygon([(105, 50), (105, 85), (140, 67)], fill='#334155')
        return img

    def browse_directory(self):
        """Spawns standard tkinter folder dialog."""
        selected_dir = filedialog.askdirectory(initialdir=self.save_path_var.get())
        if selected_dir:
            self.save_path_var.set(selected_dir)

    def open_destination_folder(self):
        """Opens output directory inside Windows File Explorer."""
        folder = self.save_path_var.get()
        if os.path.exists(folder):
            os.startfile(folder)
        else:
            messagebox.showwarning("Thư mục không tồn tại", f"Thư mục '{folder}' không tồn tại.")

    def on_format_changed(self, value):
        """Reactive UI updates when user toggles MP4/MP3 format."""
        if value == "Video (MP4)":
            self.format_var.set("video")
            # If video_data is loaded, update quality choices to actual resolutions
            if self.video_data and 'resolutions' in self.video_data:
                self.quality_menu.configure(values=self.video_data['resolutions'])
                self.quality_menu.set(self.video_data['resolutions'][0])
            else:
                self.quality_menu.configure(values=["1080p", "720p", "480p", "360p"])
                self.quality_menu.set("1080p")
        else:
            self.format_var.set("audio")
            # Set to standard audio bitrates
            audio_bitrates = ["320kbps", "256kbps", "192kbps", "128kbps"]
            self.quality_menu.configure(values=audio_bitrates)
            self.quality_menu.set("320kbps")

    # ==================== ASYNC LINK ANALYSIS ====================

    def start_url_analysis(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đường dẫn YouTube trước.")
            return
            
        self.is_analyzing = True
        self.analyze_btn.configure(state="disabled", text="Đang phân tích...")
        self.status_label.configure(text="Đang kết nối tới YouTube...", text_color="#F59E0B")
        
        # Reset Preview UI
        self.title_label.configure(text="Đang phân tích dữ liệu video...")
        self.channel_label.configure(text="Kênh: --")
        self.duration_label.configure(text="Thời lượng: --")
        self.views_label.configure(text="Lượt xem: --")
        self.download_btn.configure(state="disabled")
        
        # Get selected browser
        browser = self.cookie_menu.get()
        
        # Run resolution in a separate thread so GUI remains responsive
        threading.Thread(target=self.async_analyze_url, args=(url, browser), daemon=True).start()

    def async_analyze_url(self, url, browser):
        try:
            # Query metadata
            info = get_video_info(url, browser_cookies=browser)
            self.video_data = info
            
            # Fetch thumbnail image
            ctk_thumbnail = None
            try:
                response = requests.get(info['thumbnail'], timeout=5, stream=True)
                if response.status_code == 200:
                    image_data = response.content
                    pil_image = Image.open(io.BytesIO(image_data))
                    # Crop and resize to 16:9 (240x135)
                    pil_image = pil_image.resize((240, 135), Image.Resampling.LANCZOS)
                    ctk_thumbnail = ctk.CTkImage(light_image=pil_image, dark_image=pil_image, size=(240, 135))
            except Exception as thumb_err:
                print(f"[UI Warning] Thumbnail fetch failed: {thumb_err}")
                
            # Dispatch UI updates back to main thread
            self.after(0, lambda: self.on_analysis_success(info, ctk_thumbnail))
            
        except Exception as e:
            error_message = str(e)
            self.after(0, lambda: self.on_analysis_failure(error_message))

    def on_analysis_success(self, info, ctk_thumbnail):
        self.is_analyzing = False
        self.analyze_btn.configure(state="normal", text="Phân tích Link")
        self.status_label.configure(text="Phân tích thành công!", text_color="#10B981")
        
        # Update metadata card
        self.title_label.configure(text=info['title'])
        self.channel_label.configure(text=f"Kênh: {info['uploader']}")
        self.duration_label.configure(text=f"Thời lượng: {info['duration']}")
        
        # Format views for readability
        views = info['views']
        if views >= 1_000_000_000:
            formatted_views = f"{views / 1_000_000_000:.1f} tỷ lượt xem"
        elif views >= 1_000_000:
            formatted_views = f"{views / 1_000_000:.1f} triệu lượt xem"
        elif views >= 1_000:
            formatted_views = f"{views / 1_000:.1f} nghìn lượt xem"
        else:
            formatted_views = f"{views} lượt xem"
        self.views_label.configure(text=f"Lượt xem: {formatted_views}")
        
        # Update Thumbnail
        if ctk_thumbnail:
            self.thumbnail_label.configure(image=ctk_thumbnail)
            self.thumbnail_ctk_img = ctk_thumbnail # prevent garbage collection
            
        # Update resolution options dynamically
        self.on_format_changed(self.format_btn.get())
        
        # Enable action buttons
        self.download_btn.configure(state="normal")

    def on_analysis_failure(self, error_msg):
        self.is_analyzing = False
        self.analyze_btn.configure(state="normal", text="Phân tích Link")
        self.status_label.configure(text="Phân tích thất bại!", text_color="#EF4444")
        
        # Reset Preview UI
        self.title_label.configure(text="Lỗi: Phân tích đường dẫn không thành công.")
        self.thumbnail_label.configure(image=self.thumbnail_ctk_img) # reset to placeholder
        
        messagebox.showerror("Lỗi Phân Tích", error_msg)

    # ==================== ASYNC DOWNLOAD PROCESS ====================

    def start_download_process(self):
        if not self.video_data:
            messagebox.showwarning("Thiếu dữ liệu", "Vui lòng phân tích liên kết trước khi tải.")
            return
            
        url = self.url_entry.get().strip()
        download_dir = self.save_path_var.get()
        media_type = self.format_var.get()
        quality = self.quality_menu.get()
        browser = self.cookie_menu.get()
        
        # Create output directory if it doesn't exist
        if not os.path.exists(download_dir):
            try:
                os.makedirs(download_dir, exist_ok=True)
            except Exception as e:
                messagebox.showerror("Lỗi Thư Mục", f"Không thể tạo thư mục lưu trữ: {e}")
                return
                
        # Lock UI controls
        self.is_downloading = True
        self.toggle_ui_state("disabled")
        
        self.status_label.configure(text="Đang khởi chạy tiến trình tải...", text_color="#F59E0B")
        self.progress_bar.set(0)
        self.speed_label.configure(text="Tốc độ: 0.0 B/s")
        self.eta_label.configure(text="Thời gian còn lại: --")
        
        # Spawn thread-safe download worker
        self.download_thread = threading.Thread(
            target=self.async_download,
            args=(url, download_dir, media_type, quality, browser),
            daemon=True
        )
        self.download_thread.start()

    def async_download(self, url, download_dir, media_type, quality, browser):
        # Call synchronous downloader. Media updates are dispatched back to main loop.
        download_media(
            url=url,
            download_dir=download_dir,
            media_type=media_type,
            quality=quality,
            progress_callback=self.safe_progress_handler,
            browser_cookies=browser
        )

    def safe_progress_handler(self, progress_info):
        """Receives updates from downloader thread and pushes them securely into main thread."""
        self.after(0, lambda: self.ui_progress_updater(progress_info))

    def ui_progress_updater(self, info):
        status = info.get('status')
        
        if status == 'downloading':
            percent = info.get('percentage', 0.0)
            speed = info.get('speed', '0.0 B/s')
            eta = info.get('eta', 'Unknown')
            filename = info.get('filename', '')
            
            self.progress_bar.set(percent / 100.0)
            self.status_label.configure(text=f"Đang tải: {percent:.1f}%", text_color="#38BDF8")
            self.speed_label.configure(text=f"Tốc độ: {speed}")
            self.eta_label.configure(text=f"Còn lại: {eta}")
            
        elif status == 'processing':
            self.progress_bar.set(1.0)
            self.progress_bar.configure(progress_color="#F59E0B") # Yellow for processing/conversion
            self.status_label.configure(text="Đang xử lý / Chuyển đổi định dạng... (Vui lòng đợi)", text_color="#F59E0B")
            self.speed_label.configure(text="Đang xử lý...")
            self.eta_label.configure(text="Đang ghép nối...")
            
        elif status == 'finished':
            self.is_downloading = False
            self.toggle_ui_state("normal")
            self.progress_bar.set(1.0)
            self.progress_bar.configure(progress_color="#10B981") # Green for success
            self.status_label.configure(text="Tải xuống hoàn tất!", text_color="#10B981")
            self.speed_label.configure(text="Đã hoàn thành")
            self.eta_label.configure(text="Thành công 100%")
            
            messagebox.showinfo("Thành Công", "Tải xuống và chuyển đổi video thành công!")
            
        elif status == 'error':
            self.is_downloading = False
            self.toggle_ui_state("normal")
            self.progress_bar.set(0)
            self.progress_bar.configure(progress_color="#6366F1") # Reset progress bar color
            self.status_label.configure(text="Gặp sự cố khi tải xuống", text_color="#EF4444")
            self.speed_label.configure(text="Thất bại")
            self.eta_label.configure(text="Có lỗi xảy ra")
            
            messagebox.showerror("Lỗi Tải Xuống", info.get('error_message', 'Có lỗi không xác định xảy ra.'))

    def toggle_ui_state(self, state):
        """Locks or unlocks inputs during downloading."""
        self.url_entry.configure(state=state)
        self.analyze_btn.configure(state=state)
        self.browse_btn.configure(state=state)
        self.path_entry.configure(state=state)
        self.format_btn.configure(state=state)
        self.quality_menu.configure(state=state)
        self.cookie_menu.configure(state=state)
        self.download_btn.configure(state=state)

# Main Application Entry Point
if __name__ == "__main__":
    app = YouTubeDownloaderApp()
    app.mainloop()
