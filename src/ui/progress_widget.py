"""进度显示组件"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QProgressBar, QTextEdit, QPushButton
)
from PySide6.QtCore import Qt, Signal


class ProgressWidget(QWidget):
    """进度显示组件，显示处理阶段和实时文本"""
    
    stop_transcription_requested = Signal()  # 停止转录请求信号
    new_audio_in_progress_requested = Signal()  # 转录中新建转录请求信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ProgressWidget")
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # 顶部按钮区域
        btn_layout = QHBoxLayout()
        
        self._stop_btn = QPushButton("⏹️ 停止转录")
        self._stop_btn.clicked.connect(self.stop_transcription_requested)
        btn_layout.addWidget(self._stop_btn)
        
        self._new_audio_btn = QPushButton("📁 转录另一个音频")
        self._new_audio_btn.clicked.connect(self.new_audio_in_progress_requested)
        btn_layout.addWidget(self._new_audio_btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # 阶段标签
        self._stage_label = QLabel("准备中...")
        self._stage_label.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(self._stage_label)
        
        # 进度条
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        layout.addWidget(self._progress_bar)
        
        # 实时文本显示区域
        text_label = QLabel("识别结果:")
        text_label.setStyleSheet("font-weight: bold; margin-top: 16px;")
        layout.addWidget(text_label)
        
        self._text_display = QTextEdit()
        self._text_display.setReadOnly(True)
        self._text_display.setPlaceholderText("等待识别结果...")
        layout.addWidget(self._text_display)
    
    def update_progress(self, stage: str, progress: int):
        """
        更新进度显示
        
        Args:
            stage: 当前阶段描述
            progress: 进度百分比 (0-100)
        """
        self._stage_label.setText(stage)
        self._progress_bar.setValue(progress)
    
    def append_text(self, text: str):
        """
        追加识别文本
        
        Args:
            text: 新识别的文本片段
        """
        self._text_display.append(text)
        # 滚动到底部
        scrollbar = self._text_display.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def set_text(self, text: str):
        """
        设置完整文本
        
        Args:
            text: 完整文本内容
        """
        self._text_display.setPlainText(text)
    
    def get_text(self) -> str:
        """获取当前文本内容"""
        return self._text_display.toPlainText()
    
    def reset(self):
        """重置组件状态"""
        self._stage_label.setText("准备中...")
        self._progress_bar.setValue(0)
        self._text_display.clear()
