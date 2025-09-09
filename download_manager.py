# download_manager.py
import os
import time
import json
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
from PyQt6.QtCore import QThread, pyqtSignal
import yt_dlp

# small dataclass to carry task info
@dataclass
class DownloadTaskInfo:
    url: str
    title: Optional[str] = None
    quality: Optional[str] = None  # eg '720'
    audio_only: bool = False
    output_path: Optional[str] = None
    state: str = "queued"  # queued/downloading/paused/completed/failed/cancelled
    progress: float = 0.0
    speed: Optional[float] = None
    eta: Optional[int] = None
    downloaded_bytes: int = 0
    total_bytes: Optional[int] = None
    filename: Optional[str] = None
    error: Optional[str] = None

class YTDLDownloader(QThread):
    progress_signal = pyqtSignal(object)  # emits DownloadTaskInfo
    finished_signal = pyqtSignal(object)
    metadata_signal = pyqtSignal(dict)  # emits metadata dict
    error_signal = pyqtSignal(str)

    def __init__(self, task: DownloadTaskInfo, rate_limit: Optional[int] = None, ytdl_opts_extra: Optional[dict] = None):
        super().__init__()
        self.task = task
        self._stop_requested = False
        self._pause_requested = False
        self.rate_limit = rate_limit  # bytes/sec or None
        self.ydl_opts_extra = ytdl_opts_extra or {}

    def request_pause(self):
        self._pause_requested = True
        self.task.state = "paused"
        self.progress_signal.emit(self.task)

    def request_resume(self):
        self._pause_requested = False
        self.task.state = "downloading"
        self.progress_signal.emit(self.task)

    def request_cancel(self):
        self._stop_requested = True
        self.task.state = "cancelled"
        self.progress_signal.emit(self.task)

    def run(self):
        try:
            # Build ytdl options
            out_template = os.path.join(self.task.output_path or ".", "%(title)s.%(ext)s")
            ydl_opts = {
                'outtmpl': out_template,
                'noplaylist': True,
                'progress_hooks': [self._hook],
                'quiet': True,
                'no_warnings': True,
                'ignoreerrors': False,
                'cachedir': False,
                **self.ydl_opts_extra
            }
            if self.rate_limit:
                # yt-dlp option is 'ratelimit' in bytes/sec
                ydl_opts['ratelimit'] = self.rate_limit

            # choose postprocessors for audio
            if self.task.audio_only:
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            else:
                # if user requested quality, set format filter
                if self.task.quality:
                    # try to map "720p" -> "bestvideo[height<=720]+bestaudio/best"
                    try:
                        h = int(self.task.quality.replace("p", ""))
                        fmt = f"bestvideo[height<={h}]+bestaudio/best"
                        ydl_opts['format'] = fmt
                    except:
                        ydl_opts['format'] = 'bestvideo+bestaudio/best'
                else:
                    ydl_opts['format'] = 'bestvideo+bestaudio/best'

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # fetch metadata first (not downloading) to populate preview
                info = ydl.extract_info(self.task.url, download=False)
                # populate some fields
                self.task.title = info.get('title')
                self.task.total_bytes = None
                self.task.filename = None
                self.metadata_signal.emit(info)

                # start download
                self.task.state = "downloading"
                self.progress_signal.emit(self.task)
                # run actual download (this will trigger our progress hooks)
                ydl.download([self.task.url])

            if not self._stop_requested and self.task.state != "cancelled":
                self.task.state = "completed"
                self.task.progress = 100.0
                self.progress_signal.emit(self.task)
                self.finished_signal.emit(self.task)
        except Exception as e:
            self.task.state = "failed"
            self.task.error = str(e)
            self.error_signal.emit(str(e))
            self.progress_signal.emit(self.task)
            self.finished_signal.emit(self.task)

    def _hook(self, d: Dict[str, Any]):
        # d has status 'downloading' or 'finished'
        if d.get('status') == 'downloading':
            # if cancel requested: raise to stop? we'll set stop flag and raise to abort
            if self._stop_requested:
                raise yt_dlp.utils.DownloadError("Download cancelled by user")

            # cooperative pause: wait until unpaused
            while self._pause_requested and not self._stop_requested:
                time.sleep(0.3)

            # update task info
            downloaded = d.get('downloaded_bytes') or d.get('downloaded') or 0
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or None
            speed = d.get('speed') or None
            eta = d.get('eta') or None
            percent = None
            if total:
                try:
                    percent = round(downloaded / total * 100, 2)
                except:
                    percent = 0.0
            self.task.downloaded_bytes = downloaded
            self.task.total_bytes = total
            self.task.speed = speed
            self.task.eta = eta
            self.task.progress = percent if percent is not None else 0.0
            self.task.filename = d.get('filename') or self.task.filename
            self.progress_signal.emit(self.task)

        elif d.get('status') == 'finished':
            # finished converting/downloading part
            self.task.progress = 100.0
            self.progress_signal.emit(self.task)
