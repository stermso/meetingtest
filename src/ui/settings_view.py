"""设置视图"""
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QComboBox, QFrame, QCheckBox
)
from PySide6.QtCore import Signal


class SettingsView(QWidget):
    """设置视图，包含主题切换等选项"""
    
    theme_changed = Signal(str)  # 主题变更信号
    device_changed = Signal(str)  # 设备变更信号 (cpu/gpu)
    llm_model_changed = Signal(str)  # LLM 模型变更信号
    diarization_changed = Signal(bool)  # 话者分离开关变更信号
    timestamps_changed = Signal(bool)  # 时间戳显示开关变更信号
    follow_mode_changed = Signal(bool)  # 跟随模式开关变更信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsView")
        
        self._setup_ui()
    
    def _setup_ui(self):
        """设置 UI 布局"""
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        
        # 标题
        title = QLabel("⚙️ 设置")
        title.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(title)
        
        # 主题设置卡片
        theme_card = QFrame()
        theme_card.setFrameShape(QFrame.StyledPanel)
        theme_card.setProperty("class", "card")
        theme_layout = QHBoxLayout(theme_card)
        
        theme_label = QLabel("界面主题")
        theme_label.setStyleSheet("font-weight: bold;")
        theme_layout.addWidget(theme_label)
        
        theme_layout.addStretch()
        
        self._theme_combo = QComboBox()
        self._theme_combo.addItem("浅色", "light")
        self._theme_combo.addItem("深色", "dark")
        self._theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        theme_layout.addWidget(self._theme_combo)
        
        layout.addWidget(theme_card)
        
        # 设备选择卡片（仅 CPU）
        device_card = QFrame()
        device_card.setFrameShape(QFrame.StyledPanel)
        device_card.setProperty("class", "card")
        device_layout = QHBoxLayout(device_card)
        
        device_label = QLabel("运行设备")
        device_label.setStyleSheet("font-weight: bold;")
        device_layout.addWidget(device_label)
        
        device_desc = QLabel("(本应用仅支持 CPU 运行)")
        device_desc.setStyleSheet("color: #888;")
        device_layout.addWidget(device_desc)
        
        device_layout.addStretch()
        
        self._device_combo = QComboBox()
        self._device_combo.addItem("CPU", "cpu")
        self._device_combo.setEnabled(False)  # 禁用选择，仅显示
        device_layout.addWidget(self._device_combo)
        
        layout.addWidget(device_card)
        
        # LLM 模型选择卡片
        model_card = QFrame()
        model_card.setFrameShape(QFrame.StyledPanel)
        model_card.setProperty("class", "card")
        model_layout = QHBoxLayout(model_card)
        
        model_label = QLabel("总结模型")
        model_label.setStyleSheet("font-weight: bold;")
        model_layout.addWidget(model_label)
        
        model_desc = QLabel("(选择用于生成总结的 AI 模型)")
        model_desc.setStyleSheet("color: #888;")
        model_layout.addWidget(model_desc)
        
        model_layout.addStretch()
        
        self._model_combo = QComboBox()
        self._model_combo.setMinimumWidth(250)
        self._model_combo.currentIndexChanged.connect(self._on_model_changed)
        model_layout.addWidget(self._model_combo)
        
        layout.addWidget(model_card)
        
        # 话者分离设置卡片
        diarization_card = QFrame()
        diarization_card.setFrameShape(QFrame.StyledPanel)
        diarization_card.setProperty("class", "card")
        diarization_layout = QHBoxLayout(diarization_card)
        
        diarization_label = QLabel("话者分离")
        diarization_label.setStyleSheet("font-weight: bold;")
        diarization_layout.addWidget(diarization_label)
        
        diarization_desc = QLabel("(识别不同说话人)")
        diarization_desc.setStyleSheet("color: #888;")
        diarization_layout.addWidget(diarization_desc)
        
        diarization_layout.addStretch()
        
        self._diarization_checkbox = QCheckBox("启用")
        self._diarization_checkbox.toggled.connect(self._on_diarization_changed)
        diarization_layout.addWidget(self._diarization_checkbox)
        
        layout.addWidget(diarization_card)
        
        # 时间戳显示设置卡片
        timestamps_card = QFrame()
        timestamps_card.setFrameShape(QFrame.StyledPanel)
        timestamps_card.setProperty("class", "card")
        timestamps_layout = QHBoxLayout(timestamps_card)
        
        timestamps_label = QLabel("时间戳显示")
        timestamps_label.setStyleSheet("font-weight: bold;")
        timestamps_layout.addWidget(timestamps_label)
        
        timestamps_desc = QLabel("(显示每段文字的时间)")
        timestamps_desc.setStyleSheet("color: #888;")
        timestamps_layout.addWidget(timestamps_desc)
        
        timestamps_layout.addStretch()
        
        self._timestamps_checkbox = QCheckBox("启用")
        self._timestamps_checkbox.setChecked(True)
        self._timestamps_checkbox.toggled.connect(self._on_timestamps_changed)
        timestamps_layout.addWidget(self._timestamps_checkbox)
        
        layout.addWidget(timestamps_card)
        
        # 跟随模式设置卡片
        follow_card = QFrame()
        follow_card.setFrameShape(QFrame.StyledPanel)
        follow_card.setProperty("class", "card")
        follow_layout = QHBoxLayout(follow_card)
        
        follow_label = QLabel("跟随模式")
        follow_label.setStyleSheet("font-weight: bold;")
        follow_layout.addWidget(follow_label)
        
        follow_desc = QLabel("(播放时自动滚动文本)")
        follow_desc.setStyleSheet("color: #888;")
        follow_layout.addWidget(follow_desc)
        
        follow_layout.addStretch()
        
        self._follow_checkbox = QCheckBox("启用")
        self._follow_checkbox.setChecked(True)
        self._follow_checkbox.toggled.connect(self._on_follow_mode_changed)
        follow_layout.addWidget(self._follow_checkbox)
        
        layout.addWidget(follow_card)
        
        # 添加弹性空间
        layout.addStretch()
    
    def _on_theme_changed(self, index: int):
        """处理主题变更"""
        theme = self._theme_combo.currentData()
        self.theme_changed.emit(theme)
    
    def _on_device_changed(self, index: int):
        """处理设备变更"""
        device = self._device_combo.currentData()
        self.device_changed.emit(device)
    
    def _on_model_changed(self, index: int):
        """处理模型变更"""
        model = self._model_combo.currentData()
        if model:
            self.llm_model_changed.emit(model)
    
    def set_theme(self, theme: str):
        """
        设置当前主题
        
        Args:
            theme: 主题名称 (light/dark)
        """
        index = self._theme_combo.findData(theme)
        if index >= 0:
            self._theme_combo.blockSignals(True)
            self._theme_combo.setCurrentIndex(index)
            self._theme_combo.blockSignals(False)
    
    def set_device(self, device: str):
        """
        设置当前设备
        
        Args:
            device: 设备名称 (cpu/gpu)
        """
        index = self._device_combo.findData(device)
        if index >= 0:
            self._device_combo.blockSignals(True)
            self._device_combo.setCurrentIndex(index)
            self._device_combo.blockSignals(False)
    
    def set_llm_models(self, models: list[str], current_model: str = None):
        """
        设置可用的 LLM 模型列表
        
        Args:
            models: 模型文件名列表
            current_model: 当前选中的模型
        """
        self._model_combo.blockSignals(True)
        self._model_combo.clear()
        
        if not models:
            self._model_combo.addItem("无可用模型", "")
        else:
            for model in models:
                # 显示简化的模型名称
                display_name = model.replace('.gguf', '')
                self._model_combo.addItem(display_name, model)
        
        # 设置当前选中的模型
        if current_model:
            index = self._model_combo.findData(current_model)
            if index >= 0:
                self._model_combo.setCurrentIndex(index)
        
        self._model_combo.blockSignals(False)
    
    def _on_diarization_changed(self, checked: bool):
        """处理话者分离开关变更"""
        self.diarization_changed.emit(checked)
    
    def _on_timestamps_changed(self, checked: bool):
        """处理时间戳显示开关变更"""
        self.timestamps_changed.emit(checked)
    
    def _on_follow_mode_changed(self, checked: bool):
        """处理跟随模式开关变更"""
        self.follow_mode_changed.emit(checked)
    
    def set_diarization(self, enabled: bool):
        """设置话者分离开关状态"""
        self._diarization_checkbox.blockSignals(True)
        self._diarization_checkbox.setChecked(enabled)
        self._diarization_checkbox.blockSignals(False)
    
    def set_timestamps(self, enabled: bool):
        """设置时间戳显示开关状态"""
        self._timestamps_checkbox.blockSignals(True)
        self._timestamps_checkbox.setChecked(enabled)
        self._timestamps_checkbox.blockSignals(False)
    
    def set_follow_mode(self, enabled: bool):
        """设置跟随模式开关状态"""
        self._follow_checkbox.blockSignals(True)
        self._follow_checkbox.setChecked(enabled)
        self._follow_checkbox.blockSignals(False)
    
    def set_diarization_available(self, available: bool):
        """设置话者分离功能是否可用"""
        self._diarization_checkbox.setEnabled(available)
        if not available:
            self._diarization_checkbox.setChecked(False)
            self._diarization_checkbox.setToolTip(
                "需要安装 FunASR 库和说话人模型\n"
                "安装命令: pip install funasr\n"
                "模型: speech_campplus_sv_zh-cn_16k-common"
            )
