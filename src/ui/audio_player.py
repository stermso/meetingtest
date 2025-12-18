"""音频播放器组件"""
import os
from typing import Optional
from PySide6.QtCore import Qt, Signal, QTimer, QUrl
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QPushButton, 
    QSlider, QLabel, QStyle
)
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput


class AudioPlayerWidget(QWidget):
    """音频播放器组件"""
    
    position_changed = Signal(float)  # 播放位置变化信号（秒）
    playback_started = Signal()  # 播放开始信号
    playback_paused = Signal()  # 播放暂停信号
    playback_stopped = Signal()  # 播放停止信号
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("AudioPlayerWidget")
        
        self._player: Optional[QMediaPlayer] = None
        self._audio_output: Optional[QAudioOutput] = None
        self._duration: float = 0.0
        self._is_seeking = False
        
        self._setup_ui()
        self._setup_player()
        self._setup_timer()
    
    def _setup_ui(self):
        """设置 UI"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 8, 10, 8)
        main_layout.setSpacing(6)
        
        # 第一行：播放控制和进度条
        row1_layout = QHBoxLayout()
        row1_layout.setSpacing(8)
        
        # 播放/暂停按钮
        self._play_btn = QPushButton()
        self._play_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
        self._play_btn.setFixedSize(28, 28)
        self._play_btn.setCursor(Qt.PointingHandCursor)
        self._play_btn.clicked.connect(self._toggle_play)
        row1_layout.addWidget(self._play_btn)
        
        # 停止按钮
        self._stop_btn = QPushButton()
        self._stop_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaStop))
        self._stop_btn.setFixedSize(28, 28)
        self._stop_btn.setCursor(Qt.PointingHandCursor)
        self._stop_btn.clicked.connect(self.stop)
        row1_layout.addWidget(self._stop_btn)
        
        # 当前时间标签
        self._current_time_label = QLabel("00:00:00")
        self._current_time_label.setMinimumWidth(60)
        self._current_time_label.setStyleSheet("font-size: 12px; color: #555;")
        self._current_time_label.setAlignment(Qt.AlignCenter)
        row1_layout.addWidget(self._current_time_label)
        
        # 进度条
        self._progress_slider = QSlider(Qt.Horizontal)
        self._progress_slider.setRange(0, 1000)
        self._progress_slider.setValue(0)
        self._progress_slider.setCursor(Qt.PointingHandCursor)
        self._progress_slider.sliderPressed.connect(self._on_slider_pressed)
        self._progress_slider.sliderReleased.connect(self._on_slider_released)
        self._progress_slider.sliderMoved.connect(self._on_slider_moved)
        row1_layout.addWidget(self._progress_slider, 1)
        
        # 总时长标签
        self._duration_label = QLabel("00:00:00")
        self._duration_label.setMinimumWidth(60)
        self._duration_label.setStyleSheet("font-size: 12px; color: #555;")
        self._duration_label.setAlignment(Qt.AlignCenter)
        row1_layout.addWidget(self._duration_label)
        
        main_layout.addLayout(row1_layout)
        
        # 第二行：音量控制
        row2_layout = QHBoxLayout()
        row2_layout.setSpacing(8)
        
        row2_layout.addStretch()
        
        # 音量图标
        volume_icon = QLabel("🔊")
        volume_icon.setStyleSheet("font-size: 12px;")
        row2_layout.addWidget(volume_icon)
        
        # 音量控制
        self._volume_slider = QSlider(Qt.Horizontal)
        self._volume_slider.setRange(0, 100)
        self._volume_slider.setValue(80)
        self._volume_slider.setFixedWidth(100)
        self._volume_slider.setCursor(Qt.PointingHandCursor)
        self._volume_slider.valueChanged.connect(self._on_volume_changed)
        row2_layout.addWidget(self._volume_slider)
        
        main_layout.addLayout(row2_layout)
        
        # 初始状态
        self._set_enabled(False)
    
    def _setup_player(self):
        """设置播放器"""
        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)
        
        # 连接信号
        self._player.durationChanged.connect(self._on_duration_changed)
        self._player.positionChanged.connect(self._on_position_changed)
        self._player.playbackStateChanged.connect(self._on_state_changed)
        
        # 设置初始音量
        self._audio_output.setVolume(0.8)
    
    def _setup_timer(self):
        """设置定时器用于发送位置更新"""
        self._position_timer = QTimer(self)
        self._position_timer.setInterval(100)  # 100ms 更新一次
        self._position_timer.timeout.connect(self._emit_position)
    
    def load_audio(self, file_path: str) -> bool:
        """
        加载音频文件
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            是否加载成功
        """
        if not os.path.exists(file_path):
            return False
        
        self._player.setSource(QUrl.fromLocalFile(file_path))
        self._set_enabled(True)
        return True
    
    def play(self) -> None:
        """开始播放"""
        if self._player:
            self._player.play()
            self._position_timer.start()
    
    def pause(self) -> None:
        """暂停播放"""
        if self._player:
            self._player.pause()
            self._position_timer.stop()
    
    def stop(self) -> None:
        """停止播放"""
        if self._player:
            self._player.stop()
            self._position_timer.stop()
            self._progress_slider.setValue(0)
            self._current_time_label.setText("00:00:00")
    
    def seek(self, position_seconds: float) -> None:
        """
        跳转到指定位置
        
        Args:
            position_seconds: 位置（秒）
        """
        if self._player:
            position_ms = int(position_seconds * 1000)
            self._player.setPosition(position_ms)
    
    def set_volume(self, volume: float) -> None:
        """
        设置音量
        
        Args:
            volume: 音量 (0.0 - 1.0)
        """
        if self._audio_output:
            self._audio_output.setVolume(max(0.0, min(1.0, volume)))
            self._volume_slider.setValue(int(volume * 100))
    
    def get_position(self) -> float:
        """
        获取当前播放位置（秒）
        
        Returns:
            当前位置（秒）
        """
        if self._player:
            return self._player.position() / 1000.0
        return 0.0
    
    def get_duration(self) -> float:
        """
        获取音频总时长（秒）
        
        Returns:
            总时长（秒）
        """
        return self._duration
    
    def is_playing(self) -> bool:
        """
        是否正在播放
        
        Returns:
            True 如果正在播放
        """
        if self._player:
            return self._player.playbackState() == QMediaPlayer.PlayingState
        return False
    
    def _toggle_play(self):
        """切换播放/暂停"""
        if self.is_playing():
            self.pause()
        else:
            self.play()
    
    def _on_duration_changed(self, duration_ms: int):
        """处理时长变化"""
        self._duration = duration_ms / 1000.0
        self._duration_label.setText(self._format_time(self._duration))
    
    def _on_position_changed(self, position_ms: int):
        """处理位置变化"""
        if not self._is_seeking:
            position_seconds = position_ms / 1000.0
            self._current_time_label.setText(self._format_time(position_seconds))
            
            # 更新进度条
            if self._duration > 0:
                progress = int((position_seconds / self._duration) * 1000)
                self._progress_slider.setValue(progress)
    
    def _on_state_changed(self, state: QMediaPlayer.PlaybackState):
        """处理播放状态变化"""
        if state == QMediaPlayer.PlayingState:
            self._play_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPause))
            self.playback_started.emit()
        elif state == QMediaPlayer.PausedState:
            self._play_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self.playback_paused.emit()
        elif state == QMediaPlayer.StoppedState:
            self._play_btn.setIcon(self.style().standardIcon(QStyle.SP_MediaPlay))
            self.playback_stopped.emit()
    
    def _on_slider_pressed(self):
        """滑块按下"""
        self._is_seeking = True
    
    def _on_slider_released(self):
        """滑块释放"""
        self._is_seeking = False
        # 跳转到选择的位置
        if self._duration > 0:
            position = (self._progress_slider.value() / 1000.0) * self._duration
            self.seek(position)
    
    def _on_slider_moved(self, value: int):
        """滑块移动"""
        if self._duration > 0:
            position = (value / 1000.0) * self._duration
            self._current_time_label.setText(self._format_time(position))
    
    def _on_volume_changed(self, value: int):
        """音量变化"""
        if self._audio_output:
            self._audio_output.setVolume(value / 100.0)
    
    def _emit_position(self):
        """发送位置更新信号"""
        if self._player and not self._is_seeking:
            position = self._player.position() / 1000.0
            self.position_changed.emit(position)
    
    def _set_enabled(self, enabled: bool):
        """设置控件启用状态"""
        self._play_btn.setEnabled(enabled)
        self._stop_btn.setEnabled(enabled)
        self._progress_slider.setEnabled(enabled)
        self._volume_slider.setEnabled(enabled)
    
    @staticmethod
    def _format_time(seconds: float) -> str:
        """格式化时间为 HH:MM:SS"""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        return f"{h:02d}:{m:02d}:{s:02d}"
