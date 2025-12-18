"""音频预处理器"""
import os
import subprocess
import tempfile
from PySide6.QtCore import QObject, Signal, QThread


class AudioProcessorWorker(QThread):
    """音频处理工作线程"""
    
    processing_complete = Signal(str)  # 处理完成，返回输出路径
    processing_failed = Signal(str)  # 处理失败，返回错误信息
    
    def __init__(self, input_path: str, output_path: str, ffmpeg_path: str):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.ffmpeg_path = ffmpeg_path
    
    def run(self):
        """执行音频转换"""
        try:
            # ffmpeg 命令：转换为 16KHz 单声道 WAV
            cmd = [
                self.ffmpeg_path,
                '-i', self.input_path,
                '-ar', '16000',  # 采样率 16KHz
                '-ac', '1',      # 单声道
                '-y',            # 覆盖输出文件
                self.output_path
            ]
            
            # Windows 下需要设置 stdin=subprocess.DEVNULL 避免句柄无效错误
            result = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )
            
            if result.returncode != 0:
                self.processing_failed.emit(f"ffmpeg 错误: {result.stderr}")
                return
            
            if not os.path.exists(self.output_path):
                self.processing_failed.emit("输出文件未生成")
                return
            
            self.processing_complete.emit(self.output_path)
            
        except FileNotFoundError:
            self.processing_failed.emit("找不到 ffmpeg，请确保 ffmpeg 已安装")
        except Exception as e:
            self.processing_failed.emit(f"处理失败: {str(e)}")


class AudioProcessor(QObject):
    """音频预处理服务，将音频转换为 ASR 所需格式"""
    
    processing_complete = Signal(str)  # 处理完成，返回输出路径
    processing_failed = Signal(str)  # 处理失败，返回错误信息
    
    def __init__(self, ffmpeg_path: str = None):
        """
        初始化音频处理器
        
        Args:
            ffmpeg_path: ffmpeg 可执行文件路径，默认从 bin 目录查找
        """
        super().__init__()
        self.ffmpeg_path = ffmpeg_path or self._find_ffmpeg()
        self._worker = None
        self._temp_dir = tempfile.mkdtemp(prefix='meeting_audio_')
    
    def _find_ffmpeg(self) -> str:
        """查找 ffmpeg 路径"""
        import sys
        
        # 获取应用根目录（兼容打包后和开发环境）
        if getattr(sys, 'frozen', False):
            # 打包后的可执行文件
            app_dir = os.path.dirname(sys.executable)
        else:
            # 开发环境
            app_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        
        # 检查 bin 目录
        bin_path = os.path.join(app_dir, 'bin', 'ffmpeg.exe')
        if os.path.exists(bin_path):
            return bin_path
        
        # 检查应用同级目录
        same_level = os.path.join(app_dir, 'ffmpeg.exe')
        if os.path.exists(same_level):
            return same_level
        
        # 最后检查系统 PATH
        return 'ffmpeg'
    
    def process(self, input_path: str) -> None:
        """
        将音频转换为 16KHz 单声道 WAV
        
        Args:
            input_path: 输入音频文件路径
        """
        if not os.path.exists(input_path):
            self.processing_failed.emit(f"文件不存在: {input_path}")
            return
        
        # 生成输出文件路径
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(self._temp_dir, f"{base_name}_processed.wav")
        
        # 创建并启动工作线程
        self._worker = AudioProcessorWorker(input_path, output_path, self.ffmpeg_path)
        self._worker.processing_complete.connect(self.processing_complete)
        self._worker.processing_failed.connect(self.processing_failed)
        self._worker.start()
    
    def cleanup(self) -> None:
        """清理临时文件"""
        import shutil
        if os.path.exists(self._temp_dir):
            shutil.rmtree(self._temp_dir, ignore_errors=True)
