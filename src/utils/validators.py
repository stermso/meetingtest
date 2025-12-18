"""文件验证器"""
import os

# 支持的音频格式
SUPPORTED_AUDIO_FORMATS = {'.mp3', '.wav', '.m4a', '.aac', '.flac'}


def is_supported_audio_format(file_path: str) -> bool:
    """
    检查文件是否为支持的音频格式
    
    Args:
        file_path: 文件路径
        
    Returns:
        如果文件扩展名在支持列表中返回 True，否则返回 False
    """
    if not file_path:
        return False
    
    _, ext = os.path.splitext(file_path)
    return ext.lower() in SUPPORTED_AUDIO_FORMATS


def get_supported_formats() -> list[str]:
    """获取支持的音频格式列表"""
    return sorted(SUPPORTED_AUDIO_FORMATS)
