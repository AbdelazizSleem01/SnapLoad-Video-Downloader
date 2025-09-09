import sys
import os
import json
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox, QMenu
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt
from ui_main import MainWindowUI
from download_manager import YTDLDownloader, DownloadTaskInfo

APP_NAME = "SnapLoad — شبّك وحمّل"
HISTORY_FILE = "history.json"
SETTINGS_FILE = "settings.json"

def load_settings():
    default_settings = {
        "theme": "Dark",
        "download_folder": "downloads",
        "language": "en"
    }

    if not os.path.exists("settings.json"):
        with open("settings.json", "w", encoding="utf-8") as f:
            json.dump(default_settings, f, indent=4)
        return default_settings

    try:
        with open("settings.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        with open("settings.json", "w", encoding="utf-8") as f:
            json.dump(default_settings, f, indent=4)
        return default_settings

def save_settings(s):
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2, ensure_ascii=False)

class AppController:
    def __init__(self):
        self.settings = load_settings()
        self.app = QApplication(sys.argv)
        self.app.setApplicationDisplayName(APP_NAME)
        icon_path = os.path.join("icons", "app.png")
        if os.path.exists(icon_path):
            self.app.setWindowIcon(QIcon(icon_path))

        self.window = MainWindowUI()
        self.window.lbl_folder.setText(f"Downloads: {self.settings.get('download_folder')}")
        self.window.add_download_signal.connect(self.handle_add)
        self.window.choose_folder_signal.connect(self.handle_choose_folder)
        self.window.set_speed_signal.connect(self.handle_speed_change)
        self.window.toggle_audio_signal.connect(self.handle_audio_toggle)
        self.window.change_theme_signal.connect(self.handle_change_theme)
        self.window.pause_signal.connect(self.handle_pause)
        self.window.resume_signal.connect(self.handle_resume)
        self.window.cancel_signal.connect(self.handle_cancel)

        self.tasks = {}  # task_id -> (taskinfo, thread)
        self.history = self.load_history()
        for h in self.history:
            self.window.append_history(h.get('title', 'unknown'), h.get('file', ''))

        self.window.queue_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.window.queue_list.customContextMenuRequested.connect(self.show_queue_context_menu)
        self.window.show()

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_history(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history, f, indent=2, ensure_ascii=False)

    def handle_add(self, url):
        idx = len(self.tasks) + 1
        task_id = f"task_{idx}"
        task = DownloadTaskInfo(url=url, output_path=self.settings.get('download_folder'))
        q = self.window.quality_combo.currentText()
        if q != "Auto":
            task.quality = q
        task.audio_only = self.window.audio_only_cb.isChecked()

        speed = self.window.speed_combo.currentText()
        rate_map = {"Normal": None, "Fast": 2000000, "Very fast": 8000000}
        rate = rate_map.get(speed)

        thread = YTDLDownloader(task, rate_limit=rate)
        thread.progress_signal.connect(self.on_progress)
        thread.metadata_signal.connect(self.on_metadata)
        thread.finished_signal.connect(self.on_finished)
        thread.error_signal.connect(self.on_error)

        self.tasks[task_id] = (task, thread)
        self.window.add_queue_item(task_id, url)
        thread.start()

    def handle_choose_folder(self):
        from PyQt6.QtWidgets import QFileDialog
        folder = QFileDialog.getExistingDirectory(self.window, "Choose download folder", self.settings.get('download_folder'))
        if folder:
            self.settings['download_folder'] = folder
            save_settings(self.settings)
            self.window.lbl_folder.setText(f"Downloads: {folder}")

    def handle_speed_change(self, v):
        pass

    def handle_audio_toggle(self, b):
        pass

    def handle_change_theme(self, theme):
        self.settings['theme'] = theme
        save_settings(self.settings)
        self.window.apply_styles(theme)

    def handle_pause(self, task_id):
        if task_id in self.tasks:
            task, thread = self.tasks[task_id]
            thread.request_pause()

    def handle_resume(self, task_id):
        if task_id in self.tasks:
            task, thread = self.tasks[task_id]
            thread.request_resume()

    def handle_cancel(self, task_id):
        if task_id in self.tasks:
            task, thread = self.tasks[task_id]
            thread.request_cancel()

    def show_queue_context_menu(self, point):
        item = self.window.queue_list.itemAt(point)
        if item:
            task_id = item.data(Qt.ItemDataRole.UserRole)
            menu = QMenu(self.window)
            pause_action = menu.addAction("Pause" if not item.text().endswith(" [Paused]") else "Resume")
            cancel_action = menu.addAction("Cancel")
            action = menu.exec(self.window.queue_list.mapToGlobal(point))
            if action == pause_action:
                if item.text().endswith(" [Paused]"):
                    self.handle_resume(task_id)
                else:
                    self.handle_pause(task_id)
            elif action == cancel_action:
                self.handle_cancel(task_id)

    def on_metadata(self, info):
        self.window.update_preview(info)

    def on_progress(self, task: DownloadTaskInfo):
        items = self.window.queue_list.findItems("", Qt.MatchFlag.MatchContains)
        for item in items:
            if item.data(Qt.ItemDataRole.UserRole) == f"task_{self.tasks.keys().__iter__().__next__().split('_')[-1]}":
                self.window.update_queue_item(item.data(Qt.ItemDataRole.UserRole), task.progress, task.state)
                break
        percent = f"{task.progress:.2f}%" if task.progress else "0%"
        speed = f"{self._human_size(task.speed)}/s" if task.speed else ""
        eta = f"{task.eta}s" if task.eta else ""
        self.window.status_label.setText(f"{task.title or task.url} — {percent} {speed} {eta}")

    def on_finished(self, task: DownloadTaskInfo):
        entry = {"title": task.title or task.url, "file": task.filename or "", "state": task.state}
        self.history.insert(0, entry)
        self.window.append_history(entry['title'], entry['file'])
        self.save_history()
        if task.state == "completed":
            QMessageBox.information(self.window, "Download finished", f"{entry['title']}\nSaved to: {entry['file']}")
        elif task.state == "cancelled":
            QMessageBox.information(self.window, "Download cancelled", f"{entry['title']} was cancelled")
        self.window.update_queue_item(f"task_{self.tasks.keys().__iter__().__next__().split('_')[-1]}", task.progress, task.state)

    def on_error(self, msg):
        QMessageBox.critical(self.window, "Download error", str(msg))

    def _human_size(self, size):
        if not size:
            return ""
        units = ["Byte", "KB", "MB", "GB", "TB"]
        s = float(size)
        i = 0
        while s >= 1024 and i < len(units)-1:
            s /= 1024.0
            i += 1
        return f"{s:.2f} {units[i]}"

    def run(self):
        return self.app.exec()

if __name__ == "__main__":
    controller = AppController()
    sys.exit(controller.run())