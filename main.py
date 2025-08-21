import sys
import os
import json
import threading
import subprocess
from faster_whisper import WhisperModel
import deepl
import hashlib
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QFileDialog, QLabel, QSlider, QStyle, QMainWindow, QComboBox)
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtMultimediaWidgets import QVideoWidget
from PyQt5.QtCore import Qt, QUrl, pyqtSignal, pyqtSlot

# --- Global Variables ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEEPL_API_KEY_FILE = os.path.join(SCRIPT_DIR, "deepl_api_key.txt")
CACHE_DIR = os.path.join(SCRIPT_DIR, ".cache")

# --- Custom Clickable Slider ---
class ClickableSlider(QSlider):
    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        if event.button() == Qt.MouseButton.LeftButton:
            value = self.minimum() + (self.maximum() - self.minimum()) * event.x() / self.width()
            self.setValue(int(value))
            self.sliderMoved.emit(int(value))

class MainWindow(QMainWindow):
    subtitle_update_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("视频翻译器 v3.3 - 高速版")
        self.setGeometry(100, 100, 800, 600)
        self.deepl_translator = self.get_deepl_translator()
        self.media_player = QMediaPlayer(self)
        self.setup_ui()
        self.media_player.setVideoOutput(self.video_widget)
        self.media_player.positionChanged.connect(self.update_progress)
        self.media_player.durationChanged.connect(self.update_duration)
        self.media_player.stateChanged.connect(self.update_play_button_icon)
        self.subtitle_update_signal.connect(self.subtitle_label.setText)
        self.translation_thread = None
        self.subtitles = []

    def setup_ui(self):
        # ... (UI setup is the same)
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("文件")
        open_action = file_menu.addAction("打开视频文件...")
        open_action.triggered.connect(self.open_file)
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        self.video_widget = QVideoWidget()
        main_layout.addWidget(self.video_widget, 1)
        initial_text = "请从“文件”菜单打开视频。" if self.deepl_translator else f"错误：未在程序目录找到或无法读取 {os.path.basename(DEEPL_API_KEY_FILE)}"
        self.subtitle_label = QLabel(initial_text)
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setStyleSheet("background-color: black; color: white; font-size: 18px; padding: 5px;")
        self.subtitle_label.setFixedHeight(60)
        main_layout.addWidget(self.subtitle_label, 0)
        controls_layout = QHBoxLayout()
        self.play_button = QPushButton()
        self.play_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))
        self.play_button.clicked.connect(self.toggle_play_pause)
        controls_layout.addWidget(self.play_button)
        self.progress_slider = ClickableSlider(Qt.Orientation.Horizontal)
        self.progress_slider.sliderMoved.connect(self.set_position)
        controls_layout.addWidget(self.progress_slider)
        self.time_label = QLabel("00:00 / 00:00")
        controls_layout.addWidget(self.time_label)
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setFixedWidth(100)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.valueChanged.connect(self.media_player.setVolume)
        controls_layout.addWidget(self.volume_slider)
        self.rate_box = QComboBox()
        self.rate_box.addItems(["1.0x", "1.25x", "1.5x", "2.0x"])
        self.rate_box.currentIndexChanged.connect(self.set_playback_rate)
        controls_layout.addWidget(self.rate_box)
        main_layout.addLayout(controls_layout)

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Right:
            self.set_position(self.media_player.position() + 5000)
        elif key == Qt.Key.Key_Left:
            self.set_position(self.media_player.position() - 5000)
        elif key == Qt.Key.Key_Space:
            self.toggle_play_pause()
        else:
            super().keyPressEvent(event)

    def get_deepl_translator(self):
        try:
            with open(DEEPL_API_KEY_FILE, 'r', encoding='utf-8') as f:
                api_key = f.read().strip()
                return deepl.Translator(api_key) if api_key else None
        except Exception as e:
            print(f"Error initializing Deepl translator: {e}")
            return None

    def get_video_cache_dir(self, filepath):
        path_bytes = filepath.encode('utf-8')
        hash_id = hashlib.sha256(path_bytes).hexdigest()
        return os.path.join(CACHE_DIR, hash_id)

    def open_file(self):
        if not self.deepl_translator:
            self.subtitle_update_signal.emit(f"DeepL API密钥无效或未提供，请检查 {DEEPL_API_KEY_FILE} 文件。")
            return
        filepath, _ = QFileDialog.getOpenFileName(self, "选择视频文件", "", "Video Files (*.mp4 *.mkv *.avi *.mov)")
        if not filepath:
            return
        self.media_player.setMedia(QMediaContent(QUrl.fromLocalFile(filepath)))
        video_cache_dir = self.get_video_cache_dir(filepath)
        subtitle_path = os.path.join(video_cache_dir, "subtitles.fast.deepl.json")
        if os.path.exists(subtitle_path):
            self.subtitle_update_signal.emit("正在从缓存加载字幕...")
            with open(subtitle_path, 'r', encoding='utf-8') as f:
                self.subtitles = json.load(f)
            self.subtitle_update_signal.emit("字幕加载成功！")
            self.media_player.play()
        else:
            self.subtitle_update_signal.emit("未找到缓存，正在处理新视频(需要联网)...")
            os.makedirs(video_cache_dir, exist_ok=True)
            self.translation_thread = threading.Thread(target=self.process_video, args=(filepath, video_cache_dir))
            self.translation_thread.start()

    def process_video(self, filepath, video_cache_dir):
        try:
            self.subtitle_update_signal.emit("步骤 1/3: 提取音频...")
            audio_path = self.extract_audio(filepath, video_cache_dir)
            self.subtitle_update_signal.emit("步骤 2/3: 高速识别音频...")
            # Use faster-whisper with CPU optimization
            model = WhisperModel("medium", device="cuda", compute_type="float16")
            segments_iterator, info = model.transcribe(audio_path, beam_size=5)
            self.subtitle_update_signal.emit(f"步骤 3/3: DeepL在线翻译中...")
            self.subtitles = []
            source_texts = []
            segment_info = []
            print("开始处理Whisper转录的文本...")
            for i, segment in enumerate(segments_iterator):
                print(f"  处理第 {i+1} 段文本...")
                source_texts.append(segment.text)
                segment_info.append({"start": segment.start, "end": segment.end})
            
            self.subtitle_update_signal.emit(f"步骤 3/3: DeepL在线翻译中...")
            if not source_texts:
                self.subtitle_update_signal.emit("未识别到任何文本。")
                return
            print(f"准备翻译 {len(source_texts)} 条文本...")
            results = self.deepl_translator.translate_text(source_texts, target_lang="ZH")
            for i, info in enumerate(segment_info):
                self.subtitles.append({"start": info["start"], "end": info["end"], "text": results[i].text})
            subtitle_path = os.path.join(video_cache_dir, "subtitles.fast.deepl.json")
            with open(subtitle_path, 'w', encoding='utf-8') as f:
                json.dump(self.subtitles, f, ensure_ascii=False, indent=4)
            self.subtitle_update_signal.emit("处理完成！")
            self.media_player.play()
        except Exception as e:
            print(f"An error occurred during video processing: {e}")
            self.subtitle_update_signal.emit(f"发生错误: {e}")

    def extract_audio(self, video_path, video_cache_dir):
        output_audio_path = os.path.join(video_cache_dir, "audio.mp3")
        command = ['ffmpeg', '-i', video_path, '-q:a', '0', '-map', 'a', '-y', output_audio_path]
        subprocess.run(command, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
        return output_audio_path

    def update_progress(self, position):
        if self.progress_slider.isSliderDown(): return
        self.progress_slider.setValue(position)
        self.update_subtitle_text(position)
        self.update_time_label(position)

    def update_duration(self, duration):
        self.progress_slider.setRange(0, duration)
        self.update_time_label(self.media_player.position())

    def update_time_label(self, position):
        duration = self.media_player.duration()
        if duration == 0: return
        pos_seconds = position // 1000
        dur_seconds = duration // 1000
        pos_str = f"{pos_seconds // 60:02}:{pos_seconds % 60:02}"
        dur_str = f"{dur_seconds // 60:02}:{dur_seconds % 60:02}"
        self.time_label.setText(f"{pos_str} / {dur_str}")

    def update_subtitle_text(self, position):
        current_time_sec = position / 1000.0
        current_subtitle = " "
        for sub in self.subtitles:
            if sub["start"] <= current_time_sec <= sub["end"]:
                current_subtitle = sub["text"]
                break
        if self.subtitle_label.text() != current_subtitle:
             self.subtitle_label.setText(current_subtitle)

    def set_position(self, position):
        self.media_player.setPosition(position)

    def toggle_play_pause(self):
        if self.media_player.state() == QMediaPlayer.State.PlayingState:
            self.media_player.pause()
        else:
            self.media_player.play()

    def update_play_button_icon(self, state):
        if state == QMediaPlayer.State.PlayingState:
            self.play_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPause))
        else:
            self.play_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay))

    def set_playback_rate(self):
        rate_text = self.rate_box.currentText().replace('x', '')
        self.media_player.setPlaybackRate(float(rate_text))

def main():
    os.makedirs(CACHE_DIR, exist_ok=True)
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()