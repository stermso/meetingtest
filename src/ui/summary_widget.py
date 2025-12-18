"""总结显示组件"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QTextEdit, QFrame, QScrollArea
)
from PySide6.QtCore import Signal, Qt, QTimer

from src.data.models import MeetingSummary


class SummaryCard(QFrame):
    """总结卡片组件"""
    
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("SummaryCard")
        self.setFrameShape(QFrame.StyledPanel)
        self.setProperty("class", "card")
        
        layout = QVBoxLayout(self)
        
        # 标题
        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title_label)
        
        # 内容
        self._content_label = QLabel()
        self._content_label.setWordWrap(True)
        self._content_label.setTextFormat(Qt.PlainText)
        layout.addWidget(self._content_label)
    
    def set_content(self, content: str):
        """设置卡片内容"""
        self._content_label.setText(content)
    
    def set_list_content(self, items: list[str]):
        """设置列表内容"""
        if items:
            content = "\n".join(f"• {item}" for item in items)
        else:
            content = "暂无内容"
        self._content_label.setText(content)


class SummaryWidget(QWidget):
    """总结显示组件"""
    
    generate_requested = Signal()  # 生成总结请求信号
    retranscribe_requested = Signal()  # 重新转录请求信号
    new_audio_requested = Signal()  # 转录另一个音频请求信号
    stop_summary_requested = Signal()  # 停止总结请求信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SummaryWidget")
        
        self._typewriter_timer = QTimer(self)
        self._typewriter_timer.timeout.connect(self._typewriter_tick)
        self._typewriter_text = ""
        self._typewriter_index = 0
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # 顶部按钮区域
        btn_layout = QHBoxLayout()
        
        self._generate_btn = QPushButton("🤖 生成会议总结")
        self._generate_btn.clicked.connect(self.generate_requested)
        btn_layout.addWidget(self._generate_btn)
        
        self._stop_btn = QPushButton("⏹️ 停止总结")
        self._stop_btn.clicked.connect(self.stop_summary_requested)
        self._stop_btn.setVisible(False)
        btn_layout.addWidget(self._stop_btn)
        
        btn_layout.addStretch()
        
        self._retranscribe_btn = QPushButton("🔄 重新转录")
        self._retranscribe_btn.clicked.connect(self.retranscribe_requested)
        btn_layout.addWidget(self._retranscribe_btn)
        
        self._new_audio_btn = QPushButton("📁 转录另一个音频")
        self._new_audio_btn.clicked.connect(self.new_audio_requested)
        btn_layout.addWidget(self._new_audio_btn)
        
        layout.addLayout(btn_layout)
        
        # 生成中的文本显示
        self._generating_text = QTextEdit()
        self._generating_text.setReadOnly(True)
        self._generating_text.setPlaceholderText("点击上方按钮生成会议总结...")
        self._generating_text.setMaximumHeight(150)
        layout.addWidget(self._generating_text)
        
        # 滚动区域包含卡片
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        
        cards_widget = QWidget()
        cards_layout = QVBoxLayout(cards_widget)
        cards_layout.setSpacing(12)
        
        # 四个总结卡片
        self._overview_card = SummaryCard("📋 会议整体摘要")
        cards_layout.addWidget(self._overview_card)
        
        self._decisions_card = SummaryCard("✅ 关键决策")
        cards_layout.addWidget(self._decisions_card)
        
        self._actions_card = SummaryCard("📝 待办列表")
        cards_layout.addWidget(self._actions_card)
        
        self._risks_card = SummaryCard("⚠️ 风险与建议")
        cards_layout.addWidget(self._risks_card)
        
        cards_layout.addStretch()
        scroll.setWidget(cards_widget)
        layout.addWidget(scroll)
    
    def set_generating(self, is_generating: bool):
        """设置生成状态"""
        self._generate_btn.setEnabled(not is_generating)
        self._stop_btn.setVisible(is_generating)
        self._retranscribe_btn.setEnabled(not is_generating)
        self._new_audio_btn.setEnabled(not is_generating)
        if is_generating:
            self._generate_btn.setText("⏳ 生成中...")
            self._generating_text.clear()
        else:
            self._generate_btn.setText("🤖 生成会议总结")
    
    def append_token(self, token: str):
        """追加生成的 token（打字机效果）"""
        self._typewriter_text += token
        if not self._typewriter_timer.isActive():
            self._typewriter_timer.start(30)  # 30ms 间隔
    
    def _typewriter_tick(self):
        """打字机效果定时器回调"""
        if self._typewriter_index < len(self._typewriter_text):
            current_text = self._typewriter_text[:self._typewriter_index + 1]
            self._generating_text.setPlainText(current_text)
            self._typewriter_index += 1
            
            # 滚动到底部
            scrollbar = self._generating_text.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
        else:
            self._typewriter_timer.stop()
    
    def display_summary(self, summary: MeetingSummary):
        """
        显示会议总结
        
        Args:
            summary: 会议总结数据
        """
        self._overview_card.set_content(summary.overview or "暂无摘要")
        self._decisions_card.set_list_content(summary.key_decisions)
        self._actions_card.set_list_content(summary.action_items)
        self._risks_card.set_list_content(summary.risks_and_suggestions)
    
    def reset(self):
        """重置组件状态"""
        self._generating_text.clear()
        self._typewriter_text = ""
        self._typewriter_index = 0
        self._typewriter_timer.stop()
        
        self._overview_card.set_content("")
        self._decisions_card.set_list_content([])
        self._actions_card.set_list_content([])
        self._risks_card.set_list_content([])
