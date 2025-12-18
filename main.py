"""MeetingAssistant-Offline 应用入口"""
import sys
import os
import traceback
import faulthandler

# 启用 faulthandler 捕获段错误
faulthandler.enable()

# 设置日志文件
def setup_crash_log():
    """设置崩溃日志"""
    if getattr(sys, 'frozen', False):
        log_path = os.path.join(os.path.dirname(sys.executable), 'crash.log')
        sys.stderr = open(log_path, 'w', encoding='utf-8')

setup_crash_log()

from PySide6.QtWidgets import QApplication, QMessageBox

from src.ui.main_window import MainWindow
from src.data.config_manager import ConfigManager
from src.data.model_manager import ModelManager
from src.app_controller import AppController


def get_app_dir() -> str:
    """获取应用目录"""
    if getattr(sys, 'frozen', False):
        # 打包后的可执行文件
        return os.path.dirname(sys.executable)
    else:
        # 开发环境
        return os.path.dirname(os.path.abspath(__file__))


def main():
    """应用主入口"""
    app = QApplication(sys.argv)
    app.setApplicationName("MeetingAssistant-Offline")
    app.setApplicationDisplayName("会议助手・离线版")
    
    # 获取应用目录
    app_dir = get_app_dir()
    
    # 初始化配置管理器
    config_path = os.path.join(app_dir, 'data', 'config.json')
    config_manager = ConfigManager(config_path)
    
    # 初始化模型管理器
    models_dir = os.path.join(app_dir, 'models')
    model_manager = ModelManager(models_dir)
    
    # 检查必需模型（whisper 和 llm）
    required_status = model_manager.check_required_models()
    if not all(required_status.values()):
        message = model_manager.get_models_status_message()
        QMessageBox.warning(
            None,
            "模型检查",
            message + "\n\n应用将继续启动，但部分功能可能不可用。"
        )
    
    # 创建主窗口
    window = MainWindow(config_manager)
    
    # 创建应用控制器，集成所有组件
    records_dir = os.path.join(app_dir, 'data', 'records')
    controller = AppController(
        window=window,
        model_manager=model_manager,
        config_manager=config_manager,
        records_dir=records_dir
    )
    
    # 显示主窗口
    window.show()
    
    # 保持控制器引用
    window._controller = controller
    
    sys.exit(app.exec())


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        # 写入崩溃日志
        if getattr(sys, 'frozen', False):
            log_path = os.path.join(os.path.dirname(sys.executable), 'crash.log')
            with open(log_path, 'w', encoding='utf-8') as f:
                f.write(f"启动错误: {str(e)}\n")
                f.write(traceback.format_exc())
        raise
