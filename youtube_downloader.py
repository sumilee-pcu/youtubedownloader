# -*- coding: utf-8 -*-
import sys
import os
import threading
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QPushButton, QLabel, 
                             QProgressBar, QFileDialog, QComboBox, QMessageBox)
from PyQt6.QtCore import Qt, pyqtSignal, QObject
import yt_dlp

class DownloadSignals(QObject):
    progress = pyqtSignal(float)
    status = pyqtSignal(str)
    finished = pyqtSignal(bool, str)

class YoutubeDownloader(QMainWindow):
    def __init__(self):
        super().__init__()
        self.signals = DownloadSignals()
        self.init_ui()
        self.setup_connections()
        
    def init_ui(self):
        self.setWindowTitle("유튜브 고속 다운로더 v1.0")
        self.setFixedWidth(500)
        self.setFixedHeight(300)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        url_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("유튜브 영상 주소를 입력하세요 (URL)")
        self.download_btn = QPushButton("다운로드 시작")
        self.download_btn.setStyleSheet("background-color: #ff0000; color: white; font-weight: bold; padding: 5px;")
        url_layout.addWidget(self.url_input)
        url_layout.addWidget(self.download_btn)
        layout.addLayout(url_layout)

        path_layout = QHBoxLayout()
        self.path_label = QLineEdit(os.path.join(os.path.expanduser("~"), "Downloads"))
        self.path_label.setReadOnly(True)
        self.browse_btn = QPushButton("폴더 선택")
        path_layout.addWidget(self.path_label)
        path_layout.addWidget(self.browse_btn)
        layout.addLayout(path_layout)

        option_layout = QHBoxLayout()
        option_layout.addWidget(QLabel("최대 화질 선택:"))
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["최고 화질 (Best)", "1080p", "720p", "480p", "오디오만 (MP3)"])
        option_layout.addWidget(self.quality_combo)
        layout.addLayout(option_layout)

        self.status_label = QLabel("준비 완료")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

    def setup_connections(self):
        self.download_btn.clicked.connect(self.start_download)
        self.browse_btn.clicked.connect(self.select_folder)
        self.signals.progress.connect(self.update_progress)
        self.signals.status.connect(self.update_status)
        self.signals.finished.connect(self.download_finished)

    def select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "저장 폴더 선택")
        if folder:
            self.path_label.setText(folder)

    def update_progress(self, val):
        self.progress_bar.setValue(int(val))

    def update_status(self, text):
        self.status_label.setText(text)

    def download_finished(self, success, message):
        self.download_btn.setEnabled(True)
        if success:
            QMessageBox.information(self, "완료", "다운로드가 완료되었습니다!")
            self.progress_bar.setValue(0)
            self.status_label.setText("준비 완료")
        else:
            QMessageBox.critical(self, "오류", f"다운로드 실패: {message}")

    def progress_hook(self, d):
        if d['status'] == 'downloading':
            p = d.get('_percent_str', '0%').replace('%', '')
            try:
                self.signals.progress.emit(float(p))
                speed = d.get('_speed_str', '알 수 없음')
                eta = d.get('_eta_str', '알 수 없음')
                self.signals.status.emit(f"다운로드 중... (속도: {speed} / 남은 시간: {eta})")
            except:
                pass

    def start_download(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.warning(self, "경고", "URL을 입력해주세요.")
            return

        self.download_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        
        thread = threading.Thread(target=self.run_downloader, args=(url,))
        thread.daemon = True
        thread.start()

    def run_downloader(self, url):
        save_path = self.path_label.text()
        quality = self.quality_combo.currentText()

        ydl_opts = {
            'format': 'bestvideo+bestaudio/best',
            'outtmpl': f'{save_path}/%(title)s.%(ext)s',
            'progress_hooks': [self.progress_hook],
            'language': 'ko',
            'encoding': 'utf8'
        }

        if quality == "오디오만 (MP3)":
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        elif "1080p" in quality:
            ydl_opts['format'] = 'bestvideo[height<=1080]+bestaudio/best'
        elif "720p" in quality:
            ydl_opts['format'] = 'bestvideo[height<=720]+bestaudio/best'

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            self.signals.finished.emit(True, "")
        except Exception as e:
            self.signals.finished.emit(False, str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = YoutubeDownloader()
    window.show()
    sys.exit(app.exec())
