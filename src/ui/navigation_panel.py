"""导航面板组件"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QPushButton, QSpacerItem, QSizePolicy
from PySide6.QtCore import Signal


class NavigationPanel(QWidget):
    """左侧导航栏，固定宽度 200px"""
    
    navigation_clicked = Signal(str)  # 导航信号，参数为目标区域名称
    
    # 导航项定义
    NAV_ITEMS = [
        ('home', '🏠 主页'),
        ('records', '📝 转写记录'),
        ('settings', '⚙️ 设置'),
        ('about', 'ℹ️ 关于'),
    ]
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("NavigationPanel")
        self.setFixedWidth(200)
        
        self._buttons: dict[str, QPushButton] = {}
        self._current_section = 'home'
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 20, 0, 20)
        layout.setSpacing(4)
        
        # 添加导航按钮
        for section_id, label in self.NAV_ITEMS:
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setObjectName(f"nav_{section_id}")
            btn.clicked.connect(lambda checked, s=section_id: self._on_nav_clicked(s))
            
            self._buttons[section_id] = btn
            layout.addWidget(btn)
        
        # 添加弹性空间
        layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Minimum, QSizePolicy.Expanding))
        
        # 默认选中主页
        self.set_active('home')
    
    def _on_nav_clicked(self, section: str):
        """处理导航点击"""
        self.set_active(section)
        self.navigation_clicked.emit(section)
    
    def set_active(self, section: str) -> None:
        """
        设置当前激活的导航项
        
        Args:
            section: 区域名称
        """
        self._current_section = section
        
        # 更新按钮状态
        for section_id, btn in self._buttons.items():
            btn.setChecked(section_id == section)
    
    def get_active(self) -> str:
        """获取当前激活的导航项"""
        return self._current_section
