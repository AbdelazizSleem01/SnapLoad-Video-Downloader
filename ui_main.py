from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QFileDialog, QListWidget, QListWidgetItem, QProgressBar, QCheckBox, 
    QComboBox, QSplitter, QTextEdit
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QIcon, QDragEnterEvent, QDropEvent, QPixmap, QImage
import urllib.request

class MainWindowUI(QWidget):
    add_download_signal = pyqtSignal(str)
    choose_folder_signal = pyqtSignal()
    pause_signal = pyqtSignal(str)
    resume_signal = pyqtSignal(str)
    cancel_signal = pyqtSignal(str)
    set_speed_signal = pyqtSignal(str)
    toggle_audio_signal = pyqtSignal(bool)
    change_theme_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SnapLoad — شبّك وحمّل — Video Downloader")
        self.setMinimumSize(1000, 650)
        self.setAcceptDrops(True)
        self.setWindowIcon(QIcon("icons/app.png"))
        self.setup_ui()
        self.apply_styles("Dark")

    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(10)
        self.layout.setContentsMargins(10, 10, 10, 10)

        # 🔹 Top bar (URL + Buttons)
        top = QHBoxLayout()
        top.setSpacing(8)
        self.input_url = QLineEdit()
        self.input_url.setPlaceholderText("🔗 Paste video link (YouTube, Vimeo, TikTok, Instagram, etc.)")
        self.input_url.setToolTip("Enter a valid video URL or drag and drop a link here")
        self.input_url.setMinimumHeight(40)

        self.btn_preview = QPushButton("🔍 Preview")
        self.btn_preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_preview.setToolTip("Preview video details before downloading")
        self.btn_preview.setMinimumWidth(100)

        self.btn_add = QPushButton("➕ Add to Queue")
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.setToolTip("Add the video to the download queue")
        self.btn_add.setMinimumWidth(120)

        self.btn_folder = QPushButton("📂 Choose Folder")
        self.btn_folder.setToolTip("Select the folder where downloads will be saved")
        self.btn_folder.setMinimumWidth(120)

        self.lbl_folder = QLabel("Downloads: ./downloads")
        self.lbl_folder.setToolTip("Current download folder")

        top.addWidget(self.input_url, 2)
        top.addWidget(self.btn_preview)
        top.addWidget(self.btn_add)
        top.addWidget(self.btn_folder)
        top.addWidget(self.lbl_folder, 1)
        self.layout.addLayout(top)

        # 🔹 Options row (Quality, Audio, Speed, Theme)
        opts = QHBoxLayout()
        opts.setSpacing(10)
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["Auto", "360p", "480p", "720p", "1080p", "4K"])
        self.quality_combo.setToolTip("Select video quality (Auto selects the best available)")
        self.quality_combo.setMinimumWidth(100)

        self.audio_only_cb = QCheckBox("🎵 Audio Only (MP3)")
        self.audio_only_cb.setToolTip("Download only the audio in MP3 format")

        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["Normal", "Fast", "Very fast"])
        self.speed_combo.setToolTip("Control download speed (Normal = no limit)")
        self.speed_combo.setMinimumWidth(100)

        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])
        self.theme_combo.setToolTip("Switch between dark and light themes")
        self.theme_combo.setMinimumWidth(100)

        opts.addWidget(QLabel("🎞️ Quality"))
        opts.addWidget(self.quality_combo)
        opts.addWidget(self.audio_only_cb)
        opts.addWidget(QLabel("⚡ Speed"))
        opts.addWidget(self.speed_combo)
        opts.addWidget(QLabel("🎨 Theme"))
        opts.addWidget(self.theme_combo)
        opts.addStretch()
        self.layout.addLayout(opts)

        # 🔹 Main Splitter (Queue | Preview + History + Help)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(10)

        # Left side: Download Queue
        left = QWidget()
        left_l = QVBoxLayout(left)
        left_l.setSpacing(8)
        lbl_queue = QLabel("📋 Download Queue")
        lbl_queue.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 5px;")
        left_l.addWidget(lbl_queue)

        self.queue_list = QListWidget()
        self.queue_list.setAlternatingRowColors(True)
        self.queue_list.setSpacing(5)
        left_l.addWidget(self.queue_list, 1)
        splitter.addWidget(left)

        # Right side: Preview + History + Help
        right = QWidget()
        right_l = QVBoxLayout(right)
        right_l.setSpacing(8)

        lbl_preview = QLabel("👁️ Preview")
        lbl_preview.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 5px;")
        right_l.addWidget(lbl_preview)

        self.preview_label = QLabel("Paste a URL and click Preview to see details...")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setWordWrap(True)
        self.preview_label.setStyleSheet("border: 1px dashed #666; padding: 15px; min-height: 150px;")
        right_l.addWidget(self.preview_label)

        lbl_history = QLabel("🕑 History")
        lbl_history.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 5px;")
        right_l.addWidget(lbl_history)

        self.history_list = QListWidget()
        self.history_list.setAlternatingRowColors(True)
        self.history_list.setSpacing(5)
        right_l.addWidget(self.history_list, 1)

        lbl_help = QLabel("ℹ️ Help")
        lbl_help.setStyleSheet("font-weight: bold; font-size: 16px; margin-bottom: 5px;")
        right_l.addWidget(lbl_help)

        self.help_text = QTextEdit()
        self.help_text.setReadOnly(True)
        self.help_text.setHtml("""
            <h3>How to Use SnapLoad — شبّك وحمّل</h3>
            <p><b>1. Add a Download:</b> Paste a video URL in the input field or drag and drop a link. Click "Preview" to see details or "Add to Queue" to start downloading.</p>
            <p><b>2. Choose Settings:</b> Select video quality, audio-only mode, or download speed from the options above.</p>
            <p><b>3. Manage Downloads:</b> Right-click items in the Download Queue to pause, resume, or cancel downloads.</p>
            <p><b>4. Change Folder:</b> Click "Choose Folder" to set where files are saved.</p>
            <p><b>5. Switch Theme:</b> Use the theme dropdown to toggle between Dark and Light modes.</p>
            <p><b>Supported Platforms:</b> YouTube, Vimeo, TikTok, Instagram, and many more!</p>
        """)
        self.help_text.setStyleSheet("border: 1px solid #444; padding: 10px;")
        right_l.addWidget(self.help_text)

        splitter.addWidget(right)
        splitter.setSizes([400, 600])
        self.layout.addWidget(splitter, 1)

        # 🔹 Bottom status bar
        bottom = QHBoxLayout()
        self.status_label = QLabel("✅ Ready")
        self.status_label.setStyleSheet("font-size: 14px;")
        bottom.addWidget(self.status_label)
        bottom.addStretch()
        self.layout.addLayout(bottom)

        # Wire signals
        self.btn_add.clicked.connect(self._on_add_clicked)
        self.btn_preview.clicked.connect(self._on_preview_clicked)
        self.btn_folder.clicked.connect(lambda: self.choose_folder_signal.emit())
        self.speed_combo.currentTextChanged.connect(lambda t: self.set_speed_signal.emit(t))
        self.audio_only_cb.toggled.connect(lambda b: self.toggle_audio_signal.emit(b))
        self.theme_combo.currentTextChanged.connect(lambda t: self.change_theme_signal.emit(t))
        self.queue_list.itemClicked.connect(self._on_queue_item_clicked)

    def apply_styles(self, theme):
        """🎨 Apply theme styles"""
        if theme == "Dark":
            self.setStyleSheet("""
                QWidget { 
                    background-color: #1e1e1e; 
                    color: #e0e0e0; 
                    font-size: 13px; 
                    font-family: 'Segoe UI', Arial, sans-serif;
                }
                QLineEdit, QListWidget, QTextEdit { 
                    background: #2a2a2a; 
                    border: 1px solid #444; 
                    border-radius: 6px; 
                    padding: 6px; 
                    color: #e0e0e0;
                }
                QPushButton {
                    background: #00b894; 
                    border-radius: 8px; 
                    padding: 8px 14px; 
                    color: white;
                    font-weight: bold;
                }
                QPushButton:hover { 
                    background: #019875; 
                }
                QPushButton:pressed { 
                    background: #007a5a; 
                }
                QCheckBox { 
                    padding: 4px; 
                    color: #e samtid:0e0e0;
                }
                QComboBox { 
                    background: #2a2a2a; 
                    padding: 6px; 
                    border-radius: 6px; 
                    color: #e0e0e0;
                }
                QComboBox QAbstractItemView { 
                    background: #2a2a2a; 
                    color: #e0e0e0; 
                    selection-background-color: #00b894; 
                }
                QSplitter::handle { 
                    background: #444; 
                }
                QProgressBar { 
                    border: 1px solid #444; 
                    border-radius: 5px; 
                    background: #2a2a2a; 
                    text-align: center; 
                }
                QProgressBar::chunk { 
                    background: #00b894; 
                    border-radius: 4px; 
                }
            """)
        else:
            self.setStyleSheet("""
                QWidget { 
                    background-color: #f5f5f5; 
                    color: #333; 
                    font-size: 13px; 
                    font-family: 'Segoe UI', Arial, sans-serif;
                }
                QLineEdit, QListWidget, QTextEdit { 
                    background: #fff; 
                    border: 1px solid #ccc; 
                    border-radius: 6px; 
                    padding: 6px; 
                    color: #333;
                }
                QPushButton {
                    background: #00b894; 
                    border-radius: 8px; 
                    padding: 8px 14px; 
                    color: white;
                    font-weight: bold;
                }
                QPushButton:hover { 
                    background: #019875; 
                }
                QPushButton:pressed { 
                    background: #007a5a; 
                }
                QCheckBox { 
                    padding: 4px; 
                    color: #333;
                }
                QComboBox { 
                    background: #fff; 
                    padding: 6px; 
                    border-radius: 6px; 
                    color: #333;
                }
                QComboBox QAbstractItemView { 
                    background: #fff; 
                    color: #333; 
                    selection-background-color: #00b894; 
                }
                QSplitter::handle { 
                    background: #ccc; 
                }
                QProgressBar { 
                    border: 1px solid #ccc; 
                    border-radius: 5px; 
                    background: #fff; 
                    text-align: center; 
                }
                QProgressBar::chunk { 
                    background: #00b894; 
                    border-radius: 4px; 
                }
            """)

    # 🔹 Actions
    def _on_add_clicked(self):
        url = self.input_url.text().strip()
        if self._validate_url(url):
            self.add_download_signal.emit(url)
        else:
            self.status_label.setText("❌ Invalid URL")

    def _on_preview_clicked(self):
        url = self.input_url.text().strip()
        if self._validate_url(url):
            self.add_download_signal.emit(url)
        else:
            self.status_label.setText("❌ Invalid URL")

    def _on_queue_item_clicked(self, item):
        task_id = item.data(Qt.ItemDataRole.UserRole)
        if item.text().endswith(" [Paused]"):
            self.resume_signal.emit(task_id)
        else:
            self.pause_signal.emit(task_id)

    # 🔹 Drag and Drop
    def dragEnterEvent(self, e: QDragEnterEvent):
        if e.mimeData().hasText():
            e.acceptProposedAction()
            self.input_url.setStyleSheet("border: 2px solid #00b894;")

    def dragLeaveEvent(self, e):
        self.input_url.setStyleSheet("")

    def dropEvent(self, e: QDropEvent):
        text = e.mimeData().text()
        if text:
            url = text.splitlines()[0].strip()
            self.input_url.setText(url)
            self.input_url.setStyleSheet("")
            if self._validate_url(url):
                self.status_label.setText("✅ URL dropped successfully")
            else:
                self.status_label.setText("❌ Invalid URL dropped")

    # 🔹 Helpers
    def _validate_url(self, url: str) -> bool:
        return url.startswith(("http://", "https://")) and len(url) > 10

    def add_queue_item(self, task_id: str, title: str):
        item = QListWidgetItem(f"{title}")
        item.setData(Qt.ItemDataRole.UserRole, task_id)
        progress = QProgressBar()
        progress.setValue(0)
        progress.setMaximumHeight(20)
        self.queue_list.addItem(item)
        self.queue_list.setItemWidget(item, progress)
        return progress

    def update_queue_item(self, task_id: str, progress: float, state: str):
        items = self.queue_list.findItems("", Qt.MatchFlag.MatchContains)
        for item in items:
            if item.data(Qt.ItemDataRole.UserRole) == task_id:
                widget = self.queue_list.itemWidget(item)
                if isinstance(widget, QProgressBar):
                    widget.setValue(int(progress))
                item.setText(f"{item.text().split(' [')[0]} [{'Paused' if state == 'paused' else state.capitalize()}]")
                break

    def append_history(self, title, file):
        item = QListWidgetItem(f"{title} → {file}")
        self.history_list.addItem(item)

    def update_preview(self, info):
        title = info.get('title', 'Unknown')
        duration = info.get('duration', 'N/A')
        thumbnails = info.get('thumbnails', [])
        thumb_url = thumbnails[-1]['url'] if thumbnails else ''
        html = f"<h3>{title}</h3><p>Duration: {duration}s</p>"
        if thumb_url:
            try:
                with urllib.request.urlopen(thumb_url) as response:
                    img_data = response.read()
                image = QImage()
                image.loadFromData(img_data)
                pixmap = QPixmap.fromImage(image).scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio)
                html += f'<img src="data:image/jpeg;base64,{img_data.hex()}" width="200"/>'
            except:
                html += "<p>Thumbnail unavailable</p>"
        self.preview_label.setText(html)