"""转录编辑器组件"""
from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel, 
    QTextEdit, QHBoxLayout, QFrame
)
from PySide6.QtGui import QMouseEvent, QKeyEvent

from src.data.models import TranscriptSegment


class MultiLineTextEdit(QTextEdit):
    """支持 Ctrl+Enter 确认的多行编辑框"""
    
    confirm_edit = Signal()
    cancel_edit = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptRichText(False)
    
    def keyPressEvent(self, event: QKeyEvent):
        """处理按键事件"""
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            if event.modifiers() & Qt.ControlModifier:
                # Ctrl+Enter 确认编辑
                self.confirm_edit.emit()
                return
        elif event.key() == Qt.Key_Escape:
            # Esc 取消编辑
            self.cancel_edit.emit()
            return
        super().keyPressEvent(event)


class SegmentWidget(QFrame):
    """单个转录片段组件"""
    
    clicked = Signal(str, float)  # (segment_id, start_time)
    double_clicked = Signal(str)  # segment_id
    edited = Signal(str, str)  # (segment_id, new_text)
    edit_cancelled = Signal(str)  # segment_id
    
    def __init__(
        self, 
        segment: TranscriptSegment,
        show_timestamp: bool = True,
        show_speaker: bool = True,
        parent: Optional[QWidget] = None
    ):
        super().__init__(parent)
        self._segment = segment
        self._show_timestamp = show_timestamp
        self._show_speaker = show_speaker
        self._is_editing = False
        self._is_highlighted = False
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI"""
        self.setFrameStyle(QFrame.StyledPanel)
        self.setCursor(Qt.PointingHandCursor)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)  # 减小间距
        layout.setAlignment(Qt.AlignTop)
        
        # 时间戳标签
        if self._show_timestamp:
            self._timestamp_label = QLabel(self._segment.format_timestamp())
            self._timestamp_label.setStyleSheet("""
                color: #888; 
                font-size: 12px; 
                font-family: 'Consolas', 'Monaco', monospace;
                background: transparent;
            """)
            self._timestamp_label.setMinimumWidth(130)
            self._timestamp_label.setAlignment(Qt.AlignTop)
            layout.addWidget(self._timestamp_label)
        
        # 说话人标签
        if self._show_speaker and self._segment.speaker_id:
            self._speaker_label = QLabel(f"{self._segment.speaker_id}：")
            self._speaker_label.setStyleSheet("""
                color: #1976d2; 
                font-weight: bold;
                background: transparent;
            """)
            self._speaker_label.setMinimumWidth(35)  # 减小最小宽度
            self._speaker_label.setAlignment(Qt.AlignTop)
            layout.addWidget(self._speaker_label)
        
        # 文本标签（显示模式）
        self._text_label = QLabel(self._segment.text)
        self._text_label.setWordWrap(True)
        self._text_label.setStyleSheet("background: transparent; line-height: 1.5;")
        self._text_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        layout.addWidget(self._text_label, 1)
        
        # 多行编辑框（编辑模式，初始隐藏）
        self._text_edit = MultiLineTextEdit()
        self._text_edit.setVisible(False)
        self._text_edit.setMinimumHeight(60)
        self._text_edit.setMaximumHeight(150)
        self._text_edit.setStyleSheet("""
            QTextEdit {
                border: 1px solid #1976d2;
                border-radius: 4px;
                padding: 6px;
                background-color: #fff;
                font-size: 14px;
            }
        """)
        self._text_edit.confirm_edit.connect(self._confirm_edit)
        self._text_edit.cancel_edit.connect(self._cancel_edit)
        layout.addWidget(self._text_edit, 1)
        
        self._update_style()
    
    def mousePressEvent(self, event: QMouseEvent):
        """鼠标点击"""
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self._segment.id, self._segment.start_time)
        super().mousePressEvent(event)
    
    def mouseDoubleClickEvent(self, event: QMouseEvent):
        """鼠标双击"""
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit(self._segment.id)
            self.enable_editing()
        super().mouseDoubleClickEvent(event)
    
    def enable_editing(self):
        """启用编辑模式"""
        if self._is_editing:
            return
        
        self._is_editing = True
        self._text_label.setVisible(False)
        self._text_edit.setVisible(True)
        self._text_edit.setPlainText(self._segment.text)
        self._text_edit.setFocus()
        self._text_edit.selectAll()
        
        # 根据文本长度调整高度
        doc_height = self._text_edit.document().size().height()
        new_height = min(max(60, int(doc_height) + 20), 150)
        self._text_edit.setFixedHeight(new_height)
    
    def disable_editing(self):
        """禁用编辑模式"""
        if not self._is_editing:
            return
        
        self._is_editing = False
        self._text_edit.setVisible(False)
        self._text_label.setVisible(True)
    
    def save_and_exit(self):
        """保存编辑并退出编辑模式"""
        if self._is_editing:
            # 保存当前编辑内容
            new_text = self._text_edit.toPlainText().strip()
            if new_text and new_text != self._segment.text:
                self._segment.text = new_text
                self._segment.is_edited = True
                self._text_label.setText(new_text)
            self.disable_editing()
        # 确保显示的文本与 segment 同步
        self._text_label.setText(self._segment.text)
    
    def _confirm_edit(self):
        """确认编辑"""
        new_text = self._text_edit.toPlainText().strip()
        if new_text and new_text != self._segment.text:
            self._segment.text = new_text
            self._segment.is_edited = True
            self._text_label.setText(new_text)
            self.edited.emit(self._segment.id, new_text)
        self.disable_editing()
    
    def _cancel_edit(self):
        """取消编辑"""
        self.edit_cancelled.emit(self._segment.id)
        self.disable_editing()
    
    def _on_editing_finished(self):
        """编辑完成（失去焦点）"""
        if self._is_editing:
            # 检查是否有变化
            new_text = self._text_edit.toPlainText().strip()
            if new_text != self._segment.text:
                self._confirm_edit()
            else:
                self.edit_cancelled.emit(self._segment.id)
                self.disable_editing()
    
    def set_highlighted(self, highlighted: bool):
        """设置高亮状态"""
        self._is_highlighted = highlighted
        self._update_style()
    
    def _update_style(self):
        """更新样式"""
        if self._is_highlighted:
            # 高亮文字为蓝色背景，不显示边框
            self._text_label.setStyleSheet("""
                background-color: #e3f2fd;
                color: #1565c0;
                border-radius: 3px;
                padding: 2px 4px;
            """)
            self.setStyleSheet("""
                SegmentWidget {
                    background-color: transparent;
                    border: none;
                    border-radius: 6px;
                }
            """)
        else:
            self._text_label.setStyleSheet("""
                background-color: transparent;
                color: #333;
            """)
            self.setStyleSheet("""
                SegmentWidget {
                    background-color: transparent;
                    border: none;
                    border-radius: 6px;
                }
                SegmentWidget:hover {
                    background-color: #f8f9fa;
                }
            """)
    
    @property
    def segment(self) -> TranscriptSegment:
        """获取片段"""
        return self._segment
    
    @property
    def segment_id(self) -> str:
        """获取片段 ID"""
        return self._segment.id


class TranscriptEditorWidget(QWidget):
    """转录文本编辑器组件"""
    
    segment_edited = Signal(str, str)  # (segment_id, new_text)
    edit_cancelled = Signal(str)  # segment_id
    segment_clicked = Signal(str, float)  # (segment_id, start_time)
    
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        
        self._segments: list[TranscriptSegment] = []
        self._segment_widgets: dict[str, SegmentWidget] = {}
        self._show_timestamps = True
        self._show_speakers = True
        self._current_highlighted: Optional[str] = None
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 滚动区域
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        layout.addWidget(self._scroll_area)
        
        # 内容容器
        self._content_widget = QWidget()
        self._content_layout = QVBoxLayout(self._content_widget)
        self._content_layout.setContentsMargins(5, 5, 5, 5)
        self._content_layout.setSpacing(2)
        self._content_layout.addStretch()
        
        self._scroll_area.setWidget(self._content_widget)
    
    def display_segments(
        self, 
        segments: list[TranscriptSegment],
        show_timestamps: bool = True,
        show_speakers: bool = True
    ) -> None:
        """
        显示可编辑的转录片段
        
        Args:
            segments: 转录片段列表
            show_timestamps: 是否显示时间戳
            show_speakers: 是否显示说话人
        """
        self._segments = segments
        self._show_timestamps = show_timestamps
        self._show_speakers = show_speakers
        self._segment_widgets.clear()
        
        # 清除现有内容
        while self._content_layout.count() > 1:
            item = self._content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # 添加片段组件
        for segment in segments:
            widget = SegmentWidget(
                segment, 
                show_timestamps, 
                show_speakers
            )
            widget.clicked.connect(self._on_segment_clicked)
            widget.double_clicked.connect(self._on_segment_double_clicked)
            widget.edited.connect(self._on_segment_edited)
            widget.edit_cancelled.connect(self._on_edit_cancelled)
            
            self._segment_widgets[segment.id] = widget
            self._content_layout.insertWidget(
                self._content_layout.count() - 1, 
                widget
            )
    
    def enable_editing(self, segment_id: str) -> None:
        """启用指定片段的编辑模式"""
        if segment_id in self._segment_widgets:
            self._segment_widgets[segment_id].enable_editing()
    
    def disable_editing(self, segment_id: str) -> None:
        """禁用指定片段的编辑模式"""
        if segment_id in self._segment_widgets:
            self._segment_widgets[segment_id].disable_editing()
    
    def disable_all_editing(self) -> None:
        """禁用所有片段的编辑模式"""
        for widget in self._segment_widgets.values():
            widget.disable_editing()
    
    def save_all_edits(self) -> None:
        """保存所有编辑并退出编辑模式，同步更新显示"""
        for widget in self._segment_widgets.values():
            widget.save_and_exit()
    
    def update_segment(self, segment_id: str, new_text: str) -> None:
        """更新片段文本"""
        if segment_id in self._segment_widgets:
            widget = self._segment_widgets[segment_id]
            widget.segment.text = new_text
            widget.segment.is_edited = True
    
    def highlight_segment(self, segment_id: str) -> None:
        """高亮指定片段"""
        # 取消之前的高亮
        if self._current_highlighted and self._current_highlighted in self._segment_widgets:
            self._segment_widgets[self._current_highlighted].set_highlighted(False)
        
        # 设置新的高亮
        if segment_id in self._segment_widgets:
            self._segment_widgets[segment_id].set_highlighted(True)
            self._current_highlighted = segment_id
    
    def highlight_by_time(self, position_seconds: float) -> Optional[str]:
        """
        根据时间位置高亮对应片段
        
        Args:
            position_seconds: 时间位置（秒）
            
        Returns:
            高亮的片段 ID，如果没有找到返回 None
        """
        for segment in self._segments:
            if segment.start_time <= position_seconds < segment.end_time:
                self.highlight_segment(segment.id)
                return segment.id
        return None
    
    def scroll_to_segment(self, segment_id: str) -> None:
        """滚动到指定片段"""
        if segment_id in self._segment_widgets:
            widget = self._segment_widgets[segment_id]
            self._scroll_area.ensureWidgetVisible(widget)
    
    def clear(self) -> None:
        """清除所有片段"""
        self._segments = []
        self._segment_widgets.clear()
        self._current_highlighted = None
        
        while self._content_layout.count() > 1:
            item = self._content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def _on_segment_clicked(self, segment_id: str, start_time: float):
        """片段被点击"""
        self.segment_clicked.emit(segment_id, start_time)
    
    def _on_segment_double_clicked(self, segment_id: str):
        """片段被双击"""
        pass  # 编辑模式由 SegmentWidget 处理
    
    def _on_segment_edited(self, segment_id: str, new_text: str):
        """片段被编辑"""
        self.segment_edited.emit(segment_id, new_text)
    
    def _on_edit_cancelled(self, segment_id: str):
        """编辑被取消"""
        self.edit_cancelled.emit(segment_id)
    
    def get_segments(self) -> list[TranscriptSegment]:
        """获取所有片段（包含编辑后的内容）"""
        return self._segments
