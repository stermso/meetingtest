"""主窗口"""
import os
import sys
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QStackedWidget, QSplitter, QMessageBox
)
from PySide6.QtCore import Qt, Signal

from src.ui.navigation_panel import NavigationPanel
from src.ui.task_area import TaskArea
from src.ui.result_panel import ResultPanel
from src.ui.records_view import RecordsView
from src.ui.settings_view import SettingsView
from src.ui.about_view import AboutView
from src.data.config_manager import ConfigManager


class MainWindow(QMainWindow):
    """应用主窗口，管理三栏布局"""
    
    settings_entered = Signal()  # 进入设置页面信号
    
    def __init__(self, config_manager: ConfigManager = None):
        super().__init__()
        
        self._config_manager = config_manager
        self._setup_ui()
        self._load_theme()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        self.setWindowTitle("MeetingAssistant-Offline - 会议助手・离线版")
        self.setMinimumSize(1400, 750)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # 左侧导航面板
        self._nav_panel = NavigationPanel()
        self._nav_panel.navigation_clicked.connect(self._on_navigation)
        main_layout.addWidget(self._nav_panel)
        
        # 中间内容区域（使用 QStackedWidget 切换不同视图）
        self._content_stack = QStackedWidget()
        
        # 主页视图（任务区域 + 结果面板）
        home_widget = QWidget()
        home_layout = QHBoxLayout(home_widget)
        home_layout.setContentsMargins(0, 0, 0, 0)
        
        # 使用 QSplitter 实现可调整大小
        splitter = QSplitter(Qt.Horizontal)
        
        self._task_area = TaskArea()
        splitter.addWidget(self._task_area)
        
        self._result_panel = ResultPanel()
        splitter.addWidget(self._result_panel)
        
        # 设置初始比例
        splitter.setSizes([600, 400])
        home_layout.addWidget(splitter)
        
        self._content_stack.addWidget(home_widget)  # index 0: home
        
        # 转写记录视图
        self._records_view = RecordsView()
        self._content_stack.addWidget(self._records_view)  # index 1: records
        
        # 设置视图
        self._settings_view = SettingsView()
        self._settings_view.theme_changed.connect(self._on_theme_changed)
        self._settings_view.device_changed.connect(self._on_device_changed)
        self._settings_view.llm_model_changed.connect(self._on_llm_model_changed)
        self._content_stack.addWidget(self._settings_view)  # index 2: settings
        
        # 关于视图
        self._about_view = AboutView()
        self._content_stack.addWidget(self._about_view)  # index 3: about
        
        main_layout.addWidget(self._content_stack)
    
    def _on_navigation(self, section: str):
        """处理导航点击"""
        index_map = {
            'home': 0,
            'records': 1,
            'settings': 2,
            'about': 3
        }
        index = index_map.get(section, 0)
        self._content_stack.setCurrentIndex(index)
        
        # 进入设置页面时发送信号
        if section == 'settings':
            self.settings_entered.emit()
    
    def _load_theme(self):
        """加载主题"""
        if self._config_manager:
            theme = self._config_manager.get('theme', 'light')
            self.apply_theme(theme)
            self._settings_view.set_theme(theme)
            
            # 加载设备设置
            device = self._config_manager.get('device', 'cpu')
            self._settings_view.set_device(device)
    
    def _on_theme_changed(self, theme: str):
        """处理主题变更"""
        self.apply_theme(theme)
        if self._config_manager:
            self._config_manager.set('theme', theme)
            self._config_manager.save()
    
    def _on_device_changed(self, device: str):
        """处理设备变更"""
        if self._config_manager:
            self._config_manager.set('device', device)
            self._config_manager.save()
    
    def _on_llm_model_changed(self, model: str):
        """处理 LLM 模型变更"""
        if self._config_manager:
            self._config_manager.set('llm_model', model)
            self._config_manager.save()
    
    def apply_theme(self, theme: str):
        """
        应用主题
        
        Args:
            theme: 主题名称 (light/dark)
        """
        # 获取主题文件路径
        # 优先使用 __file__ 相对路径
        themes_dir = os.path.join(os.path.dirname(__file__), 'themes')
        theme_file = os.path.join(themes_dir, f'{theme}.qss')
        
        if os.path.exists(theme_file):
            with open(theme_file, 'r', encoding='utf-8') as f:
                stylesheet = f.read()
            self.setStyleSheet(stylesheet)
    
    def navigate_to(self, section: str):
        """
        导航到指定区域
        
        Args:
            section: 区域名称
        """
        self._nav_panel.set_active(section)
        self._on_navigation(section)
    
    def show_error(self, title: str, message: str):
        """显示错误对话框"""
        QMessageBox.critical(self, title, message)
    
    def show_info(self, title: str, message: str):
        """显示信息对话框"""
        QMessageBox.information(self, title, message)
    
    # 属性访问器
    @property
    def task_area(self) -> TaskArea:
        return self._task_area
    
    @property
    def result_panel(self) -> ResultPanel:
        return self._result_panel
    
    @property
    def records_view(self) -> RecordsView:
        return self._records_view
    
    @property
    def settings_view(self) -> SettingsView:
        return self._settings_view
