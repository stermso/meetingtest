"""AI 模型管理器"""
import os
from typing import Optional


class ModelManager:
    """AI 模型管理，检测和管理 FunASR 和 LLM 模型"""
    
    # 默认模型目录名
    WHISPER_DIR = "whisper"  # 保留向后兼容
    LLM_DIR = "llm"
    IIC_DIR = "iic"  # FunASR 模型目录
    
    # FunASR 模型子目录名
    FUNASR_ASR_MODEL = "speech_paraformer-large-vad-punc_asr_nat-zh-cn-16k-common-vocab8404-pytorch"
    FUNASR_VAD_MODEL = "speech_fsmn_vad_zh-cn-16k-common-pytorch"
    FUNASR_PUNC_MODEL = "punc_ct-transformer_cn-en-common-vocab471067-large"
    FUNASR_SPK_MODEL = "speech_campplus_sv_zh-cn_16k-common"
    
    def __init__(self, models_dir: str):
        """
        初始化模型管理器
        
        Args:
            models_dir: 模型根目录
        """
        self.models_dir = models_dir
    
    def check_models(self) -> dict[str, bool]:
        """
        检查所需模型是否存在
        
        Returns:
            字典，包含各模型的存在状态
        """
        funasr_status = self.check_funasr_models()
        return {
            'asr': funasr_status['asr'],
            'llm': self.get_llm_path() is not None,
            'diarization': funasr_status['spk'],
            'vad': funasr_status['vad'],
            'punc': funasr_status['punc'],
            # 向后兼容
            'whisper': funasr_status['asr'],
        }
    
    def check_funasr_models(self) -> dict[str, bool]:
        """
        检查 FunASR 所需的所有模型
        
        Returns:
            字典，包含各 FunASR 模型的存在状态
        """
        iic_dir = self.get_funasr_models_dir()
        
        if not iic_dir or not os.path.exists(iic_dir):
            return {
                'asr': False,
                'vad': False,
                'punc': False,
                'spk': False,
            }
        
        return {
            'asr': os.path.exists(os.path.join(iic_dir, self.FUNASR_ASR_MODEL)),
            'vad': os.path.exists(os.path.join(iic_dir, self.FUNASR_VAD_MODEL)),
            'punc': os.path.exists(os.path.join(iic_dir, self.FUNASR_PUNC_MODEL)),
            'spk': os.path.exists(os.path.join(iic_dir, self.FUNASR_SPK_MODEL)),
        }
    
    def get_funasr_models_dir(self) -> Optional[str]:
        """
        获取 FunASR 模型目录路径
        
        Returns:
            模型目录路径，如果不存在返回 None
        """
        iic_dir = os.path.join(self.models_dir, self.IIC_DIR)
        
        if os.path.exists(iic_dir):
            return iic_dir
        
        return None
    
    def get_whisper_path(self) -> Optional[str]:
        """
        获取 ASR 模型路径（向后兼容，现在返回 FunASR 模型目录）
        
        Returns:
            模型目录路径，如果不存在返回 None
        """
        # 优先使用 FunASR 模型
        iic_dir = self.get_funasr_models_dir()
        if iic_dir:
            asr_path = os.path.join(iic_dir, self.FUNASR_ASR_MODEL)
            if os.path.exists(asr_path):
                return iic_dir  # 返回 iic 目录，因为 ASREngine 需要整个目录
        
        # 回退到旧的 Whisper 模型
        whisper_dir = os.path.join(self.models_dir, self.WHISPER_DIR)
        
        if not os.path.exists(whisper_dir):
            return None
        
        # 查找 faster-whisper 模型目录
        for item in os.listdir(whisper_dir):
            item_path = os.path.join(whisper_dir, item)
            if os.path.isdir(item_path):
                # 检查是否包含模型文件
                if os.path.exists(os.path.join(item_path, 'model.bin')):
                    return item_path
        
        return None
    
    def get_llm_path(self, model_name: Optional[str] = None) -> Optional[str]:
        """
        获取 LLM 模型路径
        
        Args:
            model_name: 指定的模型文件名，如果为 None 则返回第一个找到的模型
        
        Returns:
            模型文件路径，如果不存在返回 None
        """
        llm_dir = os.path.join(self.models_dir, self.LLM_DIR)
        
        if not os.path.exists(llm_dir):
            return None
        
        # 如果指定了模型名称
        if model_name:
            model_path = os.path.join(llm_dir, model_name)
            if os.path.exists(model_path) and model_name.endswith('.gguf'):
                return model_path
            return None
        
        # 查找第一个 GGUF 模型文件
        for item in os.listdir(llm_dir):
            if item.endswith('.gguf'):
                return os.path.join(llm_dir, item)
        
        return None
    
    def list_llm_models(self) -> list[str]:
        """
        列出所有可用的 LLM 模型
        
        Returns:
            模型文件名列表
        """
        llm_dir = os.path.join(self.models_dir, self.LLM_DIR)
        
        if not os.path.exists(llm_dir):
            return []
        
        models = []
        for item in os.listdir(llm_dir):
            if item.endswith('.gguf'):
                models.append(item)
        
        return sorted(models)
    
    def get_diarization_path(self) -> Optional[str]:
        """
        获取话者分离模型路径
        
        Returns:
            模型目录路径，如果不存在返回 None
        """
        iic_dir = self.get_funasr_models_dir()
        if iic_dir:
            spk_path = os.path.join(iic_dir, self.FUNASR_SPK_MODEL)
            if os.path.exists(spk_path):
                return spk_path
        
        return None
    
    def is_diarization_available(self) -> bool:
        """
        检查话者分离模型是否可用
        
        Returns:
            True 如果 FunASR 说话人模型存在
        """
        return self.get_diarization_path() is not None
    
    def check_required_models(self) -> dict[str, bool]:
        """
        检查必需模型是否存在（不包括可选的 diarization）
        
        Returns:
            字典，包含必需模型的存在状态
        """
        funasr_status = self.check_funasr_models()
        return {
            'asr': funasr_status['asr'],
            'llm': self.get_llm_path() is not None,
        }
    
    def get_models_status_message(self) -> str:
        """
        获取模型状态消息
        
        Returns:
            描述模型状态的消息
        """
        status = self.check_models()
        funasr_status = self.check_funasr_models()
        
        missing = []
        if not status['asr']:
            missing.append('FunASR 语音识别模型 (SenseVoiceSmall)')
        if not status['llm']:
            missing.append('LLM 文本生成模型')
        
        # 可选模型信息
        optional_info = []
        if not funasr_status['vad']:
            optional_info.append('VAD 模型')
        if not funasr_status['punc']:
            optional_info.append('标点模型')
        if not funasr_status['spk']:
            optional_info.append('话者分离模型')
        
        optional_msg = ""
        if optional_info:
            optional_msg = f"\n\n（可选）以下模型未找到：{', '.join(optional_info)}"
        
        if not missing:
            if optional_msg:
                return "核心模型已就绪" + optional_msg
            return "所有模型已就绪"
        
        return f"缺少以下模型：{', '.join(missing)}\n请将模型文件放置到 models/iic 目录中。{optional_msg}"
