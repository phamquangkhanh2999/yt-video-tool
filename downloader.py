import os
import re
import sys
import threading
import yt_dlp

# Automatically integrate static-ffmpeg so FFmpeg binaries are registered globally
# for the Python process on Windows.
_ffmpeg_initialized = False

def init_ffmpeg():
    """
    Initializes static-ffmpeg, downloading the portable binaries on first run
    and adding them to the PATH so yt-dlp can locate them automatically.
    """
    global _ffmpeg_initialized
    if _ffmpeg_initialized:
        return True
    
    try:
        print("[Downloader] Initializing static-ffmpeg...")
        import static_ffmpeg
        static_ffmpeg.add_paths()
        print("[Downloader] static-ffmpeg initialized successfully. PATH updated.")
        _ffmpeg_initialized = True
        return True
    except Exception as e:
        print(f"[Downloader WARNING] Failed to initialize static-ffmpeg: {e}")
        return False

def format_duration(seconds):
    """Formats duration in seconds to HH:MM:SS or MM:SS."""
    if not seconds:
        return "Unknown"
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    else:
        return f"{minutes:02d}:{secs:02d}"

def get_video_info(url, browser_cookies=None):
    """
    Extracts metadata from a YouTube URL without downloading it.
    Returns a dictionary of relevant info or raises an exception.
    """
    # Ensure ffmpeg paths are set up in case we need postprocessors
    init_ffmpeg()
    
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'youtube_include_dash_manifest': False,
    }
    
    if browser_cookies and browser_cookies.lower() != "không dùng":
        ydl_opts['cookiesfrombrowser'] = (browser_cookies.lower(),)
        
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(url, download=False)
        except Exception as e:
            # Parse common user-friendly error messages
            err_msg = str(e)
            if "not a valid URL" in err_msg:
                raise ValueError("Đường dẫn YouTube không hợp lệ. Vui lòng kiểm tra lại.")
            elif "Incomplete YouTube ID" in err_msg:
                raise ValueError("ID video YouTube không đầy đủ hoặc bị sai.")
            elif "Private video" in err_msg:
                raise ValueError("Đây là video riêng tư. Không thể tải xuống.")
            elif "Sign in to confirm your age" in err_msg:
                raise ValueError("Video này bị giới hạn độ tuổi. Cần đăng nhập để tải.")
            else:
                raise ValueError(f"Không thể lấy thông tin video: {err_msg[:100]}...")

        # Find best thumbnail
        thumbnails = info.get('thumbnails', [])
        thumbnail_url = ""
        if thumbnails:
            # Sort thumbnails by resolution/quality if width is present
            valid_thumbnails = [t for t in thumbnails if t.get('width') is not None]
            if valid_thumbnails:
                valid_thumbnails.sort(key=lambda x: x.get('width', 0), reverse=True)
                thumbnail_url = valid_thumbnails[0]['url']
            else:
                thumbnail_url = thumbnails[-1]['url']
        else:
            thumbnail_url = info.get('thumbnail', '')

        # Analyze available resolutions (heights)
        available_resolutions = set()
        formats = info.get('formats', [])
        for f in formats:
            height = f.get('height')
            # Only keep typical progressive or DASH video formats with a visual stream
            if height and f.get('vcodec') != 'none':
                available_resolutions.add(height)
        
        # Sort resolutions from highest to lowest
        sorted_resolutions = sorted(list(available_resolutions), reverse=True)
        resolution_choices = [f"{r}p" for r in sorted_resolutions if r >= 144]
        
        # Fallback standard options if format list parsing is empty
        if not resolution_choices:
            resolution_choices = ["1080p", "720p", "480p", "360p"]

        return {
            'id': info.get('id', ''),
            'title': info.get('title', 'Unknown Title'),
            'uploader': info.get('uploader', 'Unknown Channel'),
            'duration': format_duration(info.get('duration', 0)),
            'thumbnail': thumbnail_url,
            'resolutions': resolution_choices,
            'views': info.get('view_count', 0),
        }

def download_media(url, download_dir, media_type, quality, progress_callback, browser_cookies=None):
    """
    Downloads media from a YouTube URL. Runs synchronously on the calling thread.
    
    Parameters:
    - url: The YouTube video URL
    - download_dir: Output directory
    - media_type: 'video' (MP4) or 'audio' (MP3)
    - quality: e.g., '1080p', '720p' for video; '320', '192' for audio (bitrate)
    - progress_callback: A function that will be called periodically with status updates.
      Receives a dictionary with:
        {
          'status': 'downloading' | 'processing' | 'finished' | 'error',
          'percentage': float (0-100),
          'speed': str (e.g. '12.4 MB/s'),
          'eta': str (e.g. '00:15'),
          'filename': str,
          'error_message': str (if status is 'error')
        }
    - browser_cookies: Name of browser (e.g., 'chrome', 'edge') to extract cookies from
    """
    # Enforce FFmpeg installation/availability before downloading
    init_ffmpeg()
    
    # Standardize quality parameter
    clean_quality = quality.replace('p', '') if media_type == 'video' else quality
    
    def internal_hook(d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes', 0)
            
            percent = (downloaded / total * 100) if total > 0 else 0.0
            
            # Format speed
            speed_val = d.get('speed')
            if speed_val is not None:
                if speed_val >= 1024 * 1024:
                    speed = f"{speed_val / (1024 * 1024):.1f} MB/s"
                elif speed_val >= 1024:
                    speed = f"{speed_val / 1024:.1f} KB/s"
                else:
                    speed = f"{speed_val:.0f} B/s"
            else:
                speed = "0.0 B/s"
                
            # Format ETA
            eta_val = d.get('eta')
            if eta_val is not None:
                eta = format_duration(eta_val)
            else:
                eta = "Unknown"
                
            # Get clean filename
            filename = os.path.basename(d.get('filename', ''))
            
            progress_callback({
                'status': 'downloading',
                'percentage': percent,
                'speed': speed,
                'eta': eta,
                'filename': filename,
            })
            
        elif d['status'] == 'finished':
            # This indicates that the file has finished downloading.
            # Postprocessing (e.g., merging audio/video or converting to MP3) may follow.
            progress_callback({
                'status': 'processing',
                'percentage': 100.0,
                'speed': '0.0 B/s',
                'eta': '00:00',
                'filename': os.path.basename(d.get('filename', '')),
            })

    # Prepare options based on media type
    if media_type == 'audio':
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(download_dir, '%(title)s.%(ext)s'),
            'writethumbnail': True, # Download thumbnail to embed as cover art
            'progress_hooks': [internal_hook],
            'postprocessors': [
                {
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': clean_quality, # '320', '256', '192', '128'
                },
                {
                    'key': 'EmbedThumbnail', # Embed downloaded thumbnail as album art
                },
                {
                    'key': 'FFmpegMetadata', # Add song metadata tags automatically (Title, Artist)
                    'add_metadata': True,
                }
            ],
            'quiet': True,
            'no_warnings': True,
        }
    else: # Video
        # Download best video matching resolution or lower + best audio, and merge them
        ydl_opts = {
            'format': f'bestvideo[height<={clean_quality}]+bestaudio/best[height<={clean_quality}]/best',
            'outtmpl': os.path.join(download_dir, '%(title)s.%(ext)s'),
            'merge_output_format': 'mp4',
            'progress_hooks': [internal_hook],
            'quiet': True,
            'no_warnings': True,
        }

    if browser_cookies and browser_cookies.lower() != "không dùng":
        ydl_opts['cookiesfrombrowser'] = (browser_cookies.lower(),)

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
            
        # Complete
        progress_callback({
            'status': 'finished',
            'percentage': 100.0,
            'speed': '0.0 B/s',
            'eta': '00:00',
            'filename': 'Đã hoàn thành',
        })
    except Exception as e:
        progress_callback({
            'status': 'error',
            'percentage': 0.0,
            'speed': '0.0 B/s',
            'eta': '00:00',
            'filename': '',
            'error_message': f"Lỗi tải xuống: {str(e)[:150]}",
        })
