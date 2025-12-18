"""转写记录列表视图"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QListWidget, QListWidgetItem, QPushButton
)
from PySide6.QtCore import Signal

from src.data.models import RecordSummary


class RecordsView(QWidget):
    """历史转写记录列表视图"""
    
    record_selected = Signal(str)  # 记录选择信号，参数为记录 ID
    record_deleted = Signal(str)  # 记录删除信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("RecordsView")
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # 标题
        title = QLabel("📝 转写记录")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)
        
        # 记录列表
        self._list_widget = QListWidget()
        self._list_widget.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self._list_widget)
        
        # 底部按钮
        btn_layout = QHBoxLayout()
        
        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self.refresh_requested)
        btn_layout.addWidget(refresh_btn)
        
        btn_layout.addStretch()
        
        delete_btn = QPushButton("🗑️ 删除")
        delete_btn.clicked.connect(self._on_delete_clicked)
        btn_layout.addWidget(delete_btn)
        
        layout.addLayout(btn_layout)
    
    refresh_requested = Signal()
    
    def set_records(self, records: list[RecordSummary]):
        """
        设置记录列表
        
        Args:
            records: 记录摘要列表
        """
        self._list_widget.clear()
        
        for record in records:
            item = QListWidgetItem()
            
            # 格式化显示文本
            date_str = record.created_at.strftime("%Y-%m-%d %H:%M")
            summary_icon = "✅" if record.has_summary else "⏳"
            text = f"{summary_icon} {record.filename}\n   {date_str}"
            
            item.setText(text)
            item.setData(256, record.id)  # 存储记录 ID
            
            self._list_widget.addItem(item)
    
    def _on_item_clicked(self, item: QListWidgetItem):
        """处理列表项点击"""
        record_id = item.data(256)
        if record_id:
            self.record_selected.emit(record_id)
    
    def _on_delete_clicked(self):
        """处理删除按钮点击"""
        current_item = self._list_widget.currentItem()
        if current_item:
            record_id = current_item.data(256)
            if record_id:
                self.record_deleted.emit(record_id)
    
    def get_selected_id(self) -> str:
        """获取当前选中的记录 ID"""
        current_item = self._list_widget.currentItem()
        if current_item:
            return current_item.data(256) or ""
        return ""
