"""关于视图"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt


class AboutView(QWidget):
    """关于视图，显示应用信息"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("AboutView")
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(16)
        
        # 应用图标
        icon_label = QLabel("🎤")
        icon_label.setStyleSheet("font-size: 64px;")
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)
        
        # 应用名称
        name_label = QLabel("MeetingAssistant-Offline")
        name_label.setStyleSheet("font-size: 24px; font-weight: bold;")
        name_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(name_label)
        
        # 中文名称
        cn_name_label = QLabel("会议助手・离线版")
        cn_name_label.setStyleSheet("font-size: 16px; color: #666666;")
        cn_name_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(cn_name_label)
        
        # 版本
        version_label = QLabel("版本 1.0.0")
        version_label.setStyleSheet("color: #888888;")
        version_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_label)
        
        # 描述
        desc_label = QLabel(
            "一个完全离线运行的会议录音转写和总结工具。\n"
            "使用 FunASR 进行语音识别和话者分离，\n"
            "使用本地 LLM 生成会议总结。"
        )
        desc_label.setStyleSheet("color: #666666; margin-top: 20px;")
        desc_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(desc_label)
        
        # 技术栈
        tech_label = QLabel(
            "技术栈: PySide6 | FunASR | Llama.cpp"
        )
        tech_label.setStyleSheet("color: #aaaaaa; margin-top: 30px;")
        tech_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(tech_label)
        
        layout.addStretch()
