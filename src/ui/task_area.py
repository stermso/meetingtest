"""任务区域组件"""
from PySide6.QtWidgets import QStackedWidget, QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Signal

from src.ui.upload_widget import UploadWidget
from src.ui.progress_widget import ProgressWidget
from src.ui.summary_widget import SummaryWidget


class TaskArea(QStackedWidget):
    """中间任务区，包含上传、转写、总结界面"""
    
    file_uploaded = Signal(str)  # 文件上传信号
    summarize_requested = Signal()  # 总结请求信号
    retranscribe_requested = Signal()  # 重新转录请求信号
    new_audio_requested = Signal()  # 转录另一个音频请求信号
    stop_summary_requested = Signal()  # 停止总结请求信号
    stop_transcription_requested = Signal()  # 停止转录请求信号
    new_audio_in_progress_requested = Signal()  # 转录中新建转录请求信号
    
    # 视图索引
    VIEW_UPLOAD = 0
    VIEW_PROGRESS = 1
    VIEW_SUMMARY = 2
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TaskArea")
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        # 上传视图
        self._upload_widget = UploadWidget()
        self._upload_widget.file_selected.connect(self.file_uploaded)
        self.addWidget(self._upload_widget)
        
        # 进度视图
        self._progress_widget = ProgressWidget()
        self._progress_widget.stop_transcription_requested.connect(self.stop_transcription_requested)
        self._progress_widget.new_audio_in_progress_requested.connect(self.new_audio_in_progress_requested)
        self.addWidget(self._progress_widget)
        
        # 总结视图
        self._summary_widget = SummaryWidget()
        self._summary_widget.generate_requested.connect(self.summarize_requested)
        self._summary_widget.retranscribe_requested.connect(self.retranscribe_requested)
        self._summary_widget.new_audio_requested.connect(self.new_audio_requested)
        self._summary_widget.stop_summary_requested.connect(self.stop_summary_requested)
        self.addWidget(self._summary_widget)
    
    def show_upload_view(self):
        """显示文件上传界面"""
        self.setCurrentIndex(self.VIEW_UPLOAD)
    
    def show_progress_view(self):
        """显示转写进度界面"""
        self.setCurrentIndex(self.VIEW_PROGRESS)
    
    def show_summary_view(self):
        """显示总结生成界面"""
        self.setCurrentIndex(self.VIEW_SUMMARY)
    
    def update_progress(self, stage: str, progress: int):
        """更新进度显示"""
        self._progress_widget.update_progress(stage, progress)
    
    def append_transcript_text(self, text: str):
        """追加转写文本"""
        self._progress_widget.append_text(text)
    
    def get_transcript(self) -> str:
        """获取转写文本"""
        return self._progress_widget.get_text()
    
    def set_summary_generating(self, is_generating: bool):
        """设置总结生成状态"""
        self._summary_widget.set_generating(is_generating)
    
    def append_summary_token(self, token: str):
        """追加总结 token"""
        self._summary_widget.append_token(token)
    
    def display_summary(self, summary):
        """显示会议总结"""
        self._summary_widget.display_summary(summary)
    
    def reset(self):
        """重置所有视图"""
        self._progress_widget.reset()
        self._summary_widget.reset()
        self.show_upload_view()
    
    @property
    def upload_widget(self) -> UploadWidget:
        return self._upload_widget
    
    @property
    def progress_widget(self) -> ProgressWidget:
        return self._progress_widget
    
    @property
    def summary_widget(self) -> SummaryWidget:
        return self._summary_widget
