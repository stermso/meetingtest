"""文件上传组件"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QFileDialog
from PySide6.QtCore import Signal, Qt
from PySide6.QtGui import QDragEnterEvent, QDropEvent

from src.utils.validators import is_supported_audio_format, get_supported_formats


class UploadWidget(QWidget):
    """文件上传组件，支持拖拽和点击选择"""
    
    file_selected = Signal(str)  # 文件选择信号，参数为文件路径
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("UploadWidget")
        self.setAcceptDrops(True)
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)
        
        # 图标
        icon_label = QLabel("🎤")
        icon_label.setStyleSheet("font-size: 48px;")
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)
        
        # 标题
        title_label = QLabel("拖拽音频文件到此处")
        title_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # 说明文字
        formats = ', '.join(get_supported_formats())
        hint_label = QLabel(f"支持格式: {formats}")
        hint_label.setStyleSheet("color: #888888;")
        hint_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(hint_label)
        
        # 或者分隔
        or_label = QLabel("或者")
        or_label.setStyleSheet("color: #aaaaaa;")
        or_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(or_label)
        
        # 选择文件按钮
        select_btn = QPushButton("选择文件")
        select_btn.setFixedWidth(150)
        select_btn.clicked.connect(self._on_select_clicked)
        layout.addWidget(select_btn, alignment=Qt.AlignCenter)
        
        # 错误提示标签
        self._error_label = QLabel("")
        self._error_label.setStyleSheet("color: #f44336;")
        self._error_label.setAlignment(Qt.AlignCenter)
        self._error_label.hide()
        layout.addWidget(self._error_label)
    
    def _on_select_clicked(self):
        """处理选择文件按钮点击"""
        formats = get_supported_formats()
        filter_str = "音频文件 (" + " ".join(f"*{fmt}" for fmt in formats) + ")"
        
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择音频文件",
            "",
            filter_str
        )
        
        if file_path:
            self._handle_file(file_path)
    
    def _handle_file(self, file_path: str):
        """处理选择的文件"""
        if is_supported_audio_format(file_path):
            self._error_label.hide()
            self.file_selected.emit(file_path)
        else:
            self._show_error("不支持的文件格式")
    
    def _show_error(self, message: str):
        """显示错误信息"""
        self._error_label.setText(message)
        self._error_label.show()
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """拖拽进入事件"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """拖拽放下事件"""
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            self._handle_file(file_path)
