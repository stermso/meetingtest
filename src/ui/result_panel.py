"""结果面板组件"""
from typing import Optional
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QTextEdit, QTabWidget, QFileDialog,
    QMessageBox
)
from PySide6.QtCore import Signal

from src.data.models import MeetingSummary, TranscriptSegment
from src.data.export_service import ExportService
from src.ui.audio_player import AudioPlayerWidget
from src.ui.transcript_editor import TranscriptEditorWidget


class ResultPanel(QWidget):
    """右侧结果展示区"""
    
    export_requested = Signal(str, str)  # (format, content)
    segment_clicked = Signal(float)  # 点击片段时发出，传递时间戳
    transcript_edited = Signal(str, str)  # (segment_id, new_text)
    save_requested = Signal(list)  # 保存编辑后的片段列表
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ResultPanel")
        self.setMinimumWidth(350)
        
        self._export_service = ExportService()
        self._current_transcript = ""
        self._current_summary_text = ""
        self._current_segments: list[TranscriptSegment] = []
        self._follow_mode = True
        self._show_timestamps = True
        self._show_speakers = True
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # 标题
        title = QLabel("📄 结果")
        title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(title)
        
        # 音频播放器
        self._audio_player = AudioPlayerWidget()
        self._audio_player.position_changed.connect(self._on_audio_position_changed)
        self._audio_player.setVisible(False)  # 初始隐藏
        layout.addWidget(self._audio_player)
        
        # 保存按钮区域
        control_layout = QHBoxLayout()
        control_layout.addStretch()
        
        # 保存编辑按钮
        self._save_btn = QPushButton("💾 保存修改")
        self._save_btn.setFixedSize(90, 28)
        self._save_btn.setStyleSheet("""
            QPushButton {
                font-size: 12px;
                padding: 4px 8px;
                background-color: #4caf50;
            }
            QPushButton:hover {
                background-color: #43a047;
            }
        """)
        self._save_btn.clicked.connect(self._on_save_edits)
        self._save_btn.setVisible(False)
        control_layout.addWidget(self._save_btn)
        
        layout.addLayout(control_layout)
        
        # 标签页
        self._tabs = QTabWidget()
        
        # 转写文本标签页
        transcript_widget = QWidget()
        transcript_layout = QVBoxLayout(transcript_widget)
        
        # 转录编辑器（用于带时间戳的片段）
        self._transcript_editor = TranscriptEditorWidget()
        self._transcript_editor.segment_clicked.connect(self._on_segment_clicked)
        self._transcript_editor.segment_edited.connect(self._on_segment_edited)
        self._transcript_editor.setVisible(False)
        transcript_layout.addWidget(self._transcript_editor)
        
        # 纯文本显示（向后兼容）
        self._transcript_text = QTextEdit()
        self._transcript_text.setReadOnly(True)
        self._transcript_text.setPlaceholderText("转写文本将显示在这里...")
        transcript_layout.addWidget(self._transcript_text)
        
        self._tabs.addTab(transcript_widget, "转写文本")
        
        # 会议总结标签页
        summary_widget = QWidget()
        summary_layout = QVBoxLayout(summary_widget)
        self._summary_text = QTextEdit()
        self._summary_text.setReadOnly(True)
        self._summary_text.setPlaceholderText("会议总结将显示在这里...")
        summary_layout.addWidget(self._summary_text)
        self._tabs.addTab(summary_widget, "会议总结")
        
        layout.addWidget(self._tabs)
        
        # 导出按钮区域
        export_layout = QHBoxLayout()
        export_layout.setSpacing(10)
        
        export_label = QLabel("导出:")
        export_label.setStyleSheet("font-weight: bold;")
        export_layout.addWidget(export_label)
        
        for fmt, label in [('txt', 'TXT'), ('md', 'MD'), ('docx', 'DOCX'), ('pdf', 'PDF')]:
            btn = QPushButton(label)
            btn.setFixedSize(65, 32)
            btn.setStyleSheet("""
                QPushButton {
                    font-size: 12px;
                    font-weight: bold;
                    padding: 4px 8px;
                }
            """)
            btn.clicked.connect(lambda checked, f=fmt: self._on_export(f))
            export_layout.addWidget(btn)
        
        export_layout.addStretch()
        layout.addLayout(export_layout)
    
    def display_transcript(self, text: str):
        """
        显示转写文本
        
        Args:
            text: 转写文本内容
        """
        self._current_transcript = text
        self._transcript_text.setPlainText(text)
        self._tabs.setCurrentIndex(0)
    
    def append_transcript(self, text: str):
        """追加转写文本"""
        self._current_transcript += text + "\n"
        self._transcript_text.append(text)
    
    def display_summary(self, summary: MeetingSummary):
        """
        显示会议总结
        
        Args:
            summary: 会议总结数据
        """
        text = self._format_summary(summary)
        self._current_summary_text = text
        self._summary_text.setPlainText(text)
        self._tabs.setCurrentIndex(1)
    
    def display_summary_text(self, text: str):
        """显示原始总结文本"""
        self._current_summary_text = text
        self._summary_text.setPlainText(text)
        self._tabs.setCurrentIndex(1)
    
    def append_summary_text(self, text: str):
        """追加总结文本"""
        self._current_summary_text += text
        self._summary_text.setPlainText(self._current_summary_text)
    
    def _format_summary(self, summary: MeetingSummary) -> str:
        """格式化会议总结为文本"""
        lines = []
        
        lines.append("## 会议整体摘要")
        lines.append(summary.overview or "暂无")
        lines.append("")
        
        lines.append("## 关键决策")
        for item in summary.key_decisions:
            lines.append(f"- {item}")
        if not summary.key_decisions:
            lines.append("暂无")
        lines.append("")
        
        lines.append("## 待办列表")
        for item in summary.action_items:
            lines.append(f"- {item}")
        if not summary.action_items:
            lines.append("暂无")
        lines.append("")
        
        lines.append("## 风险与建议")
        for item in summary.risks_and_suggestions:
            lines.append(f"- {item}")
        if not summary.risks_and_suggestions:
            lines.append("暂无")
        
        return "\n".join(lines)
    
    def _on_export(self, fmt: str):
        """处理导出请求"""
        # 获取当前标签页的内容
        current_index = self._tabs.currentIndex()
        if current_index == 0:
            content = self._current_transcript
            default_name = "transcript"
        else:
            content = self._current_summary_text
            default_name = "summary"
        
        if not content:
            return
        
        # 选择保存位置
        ext_map = {'txt': 'txt', 'md': 'md', 'docx': 'docx', 'pdf': 'pdf'}
        filter_map = {
            'txt': '文本文件 (*.txt)',
            'md': 'Markdown 文件 (*.md)',
            'docx': 'Word 文档 (*.docx)',
            'pdf': 'PDF 文档 (*.pdf)'
        }
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出文件",
            f"{default_name}.{ext_map[fmt]}",
            filter_map[fmt]
        )
        
        if file_path:
            success = False
            if fmt == 'txt':
                success = self._export_service.export_txt(content, file_path)
            elif fmt == 'md':
                success = self._export_service.export_markdown(content, file_path)
            elif fmt == 'docx':
                success = self._export_service.export_docx(content, file_path)
            elif fmt == 'pdf':
                success = self._export_service.export_pdf(content, file_path)
            
            if success:
                QMessageBox.information(
                    self, 
                    "导出成功", 
                    f"文件已保存到:\n{file_path}"
                )
            else:
                QMessageBox.warning(
                    self,
                    "导出失败",
                    "文件导出失败，请检查路径和权限"
                )
            self.export_requested.emit(fmt, file_path if success else "")
    
    def reset(self):
        """重置面板"""
        self._current_transcript = ""
        self._current_summary_text = ""
        self._current_segments = []
        self._transcript_text.clear()
        self._summary_text.clear()
        self._transcript_editor.clear()
        self._audio_player.stop()
        self._audio_player.setVisible(False)
        self._save_btn.setVisible(False)
        self._transcript_editor.setVisible(False)
        self._transcript_text.setVisible(True)
    
    def load_audio(self, audio_path: str) -> bool:
        """
        加载音频文件
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            是否加载成功
        """
        success = self._audio_player.load_audio(audio_path)
        if success:
            self._audio_player.setVisible(True)
        return success
    
    def display_transcript_segments(
        self, 
        segments: list[TranscriptSegment],
        show_timestamps: bool = True,
        show_speakers: bool = True
    ) -> None:
        """
        显示带时间戳和说话人的转录片段
        
        Args:
            segments: 转录片段列表
            show_timestamps: 是否显示时间戳
            show_speakers: 是否显示说话人
        """
        self._current_segments = segments
        self._show_timestamps = show_timestamps
        self._show_speakers = show_speakers
        
        # 切换到编辑器视图
        self._transcript_text.setVisible(False)
        self._transcript_editor.setVisible(True)
        self._save_btn.setVisible(True)
        self._transcript_editor.display_segments(segments, show_timestamps, show_speakers)
        
        # 同时更新纯文本（用于导出）
        self._current_transcript = "\n".join(
            seg.format_display(show_timestamps, show_speakers) for seg in segments
        )
        
        self._tabs.setCurrentIndex(0)
    
    def highlight_segment(self, segment_index: int) -> None:
        """高亮指定片段"""
        if 0 <= segment_index < len(self._current_segments):
            segment_id = self._current_segments[segment_index].id
            self._transcript_editor.highlight_segment(segment_id)
    
    def scroll_to_segment(self, segment_index: int) -> None:
        """滚动到指定片段"""
        if 0 <= segment_index < len(self._current_segments):
            segment_id = self._current_segments[segment_index].id
            self._transcript_editor.scroll_to_segment(segment_id)
    
    def set_follow_mode(self, enabled: bool) -> None:
        """设置跟随模式"""
        self._follow_mode = enabled
    
    def _on_segment_clicked(self, segment_id: str, start_time: float):
        """片段被点击"""
        # 跳转音频到对应位置
        self._audio_player.seek(start_time)
        self.segment_clicked.emit(start_time)
    
    def _on_segment_edited(self, segment_id: str, new_text: str):
        """片段被编辑"""
        self.transcript_edited.emit(segment_id, new_text)
    
    def _on_audio_position_changed(self, position: float):
        """音频播放位置变化"""
        # 根据位置高亮对应片段
        segment_id = self._transcript_editor.highlight_by_time(position)
        
        # 如果跟随模式开启，滚动到高亮片段
        if self._follow_mode and segment_id:
            self._transcript_editor.scroll_to_segment(segment_id)
    
    def _on_save_edits(self):
        """保存编辑"""
        # 先退出所有编辑状态并同步文本显示
        self._transcript_editor.save_all_edits()
        
        segments = self._transcript_editor.get_segments()
        # 更新纯文本内容
        self._current_transcript = "\n".join(
            seg.format_display(self._show_timestamps, self._show_speakers) 
            for seg in segments
        )
        # 更新 segments 列表
        self._current_segments = segments
        # 发出保存信号
        self.save_requested.emit(segments)
        QMessageBox.information(self, "保存成功", "转录文本修改已保存")
    
    def get_audio_player(self) -> AudioPlayerWidget:
        """获取音频播放器"""
        return self._audio_player
    
    def get_transcript_editor(self) -> TranscriptEditorWidget:
        """获取转录编辑器"""
        return self._transcript_editor
