"""应用配置管理器"""
import json
import os
from typing import Any

from src.data.models import AppConfig


class ConfigManager:
    """应用配置管理"""
    
    def __init__(self, config_path: str):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self._config: dict[str, Any] = {}
        self._load()
    
    def _load(self) -> None:
        """从文件加载配置"""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    self._config = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._config = {}
        else:
            self._config = {}
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项
        
        Args:
            key: 配置键
            default: 默认值
            
        Returns:
            配置值或默认值
        """
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """
        设置配置项
        
        Args:
            key: 配置键
            value: 配置值
        """
        self._config[key] = value
    
    def save(self) -> None:
        """保存配置到文件"""
        # 确保目录存在
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        
        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, ensure_ascii=False, indent=2)
    
    def to_app_config(self) -> AppConfig:
        """转换为 AppConfig 对象"""
        return AppConfig(
            theme=self.get('theme', 'light'),
            language=self.get('language', 'zh'),
            last_export_dir=self.get('last_export_dir', ''),
            enable_diarization=self.get('enable_diarization', False),
            enable_timestamps=self.get('enable_timestamps', True),
            follow_mode=self.get('follow_mode', True)
        )
    
    def from_app_config(self, config: AppConfig) -> None:
        """从 AppConfig 对象更新配置"""
        self.set('theme', config.theme)
        self.set('language', config.language)
        self.set('last_export_dir', config.last_export_dir)
        self.set('enable_diarization', config.enable_diarization)
        self.set('enable_timestamps', config.enable_timestamps)
        self.set('follow_mode', config.follow_mode)
