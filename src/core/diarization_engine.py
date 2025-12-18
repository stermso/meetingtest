"""话者分离引擎 - 简化版

注意：在 FunASR 架构中，话者分离已集成到 ASREngine 中。
此类保留用于向后兼容和独立话者分离场景。
"""
import os
from typing import Optional, List

from PySide6.QtCore import QObject, Signal, QThread

from src.data.models import SpeakerSegment


class DiarizationWorker(QThread):
    """话者分离工作线程（使用 FunASR）"""
    
    progress_updated = Signal(str, int)
    diarization_complete = Signal(list)
    diarization_failed = Signal(str)
    
    def __init__(self, audio_path: str, model_path: Optional[str] = None):
        super().__init__()
        self.audio_path = audio_path
        self.model_path = model_path
    
    def run(self):
        """执行话者分离"""
        try:
            self.progress_updated.emit("正在加载模型...", 10)
            
            # 使用 FunASR 进行话者分离
            from funasr import AutoModel
            
            # 构建模型路径
            if self.model_path and os.path.exists(self.model_path):
                spk_model_path = self.model_path
            else:
                self.diarization_failed.emit("话者分离模型路径不存在")
                return
            
            # 查找 VAD 模型（同目录下）
            parent_dir = os.path.dirname(spk_model_path)
            vad_model_path = os.path.join(parent_dir, "speech_fsmn_vad_zh-cn-16k-common-pytorch")
            
            self.progress_updated.emit("正在加载 FunASR 模型...", 20)
            
            # 加载模型（仅用于话者分离）
            model_kwargs = {
                "model": spk_model_path,
                "device": "cpu",
                "disable_update": True,
            }
            
            if os.path.exists(vad_model_path):
                model_kwargs["vad_model"] = vad_model_path
            
            model = AutoModel(**model_kwargs)
            
            self.progress_updated.emit("正在进行话者分离...", 40)
            
            # 执行推理
            result = model.generate(
                input=self.audio_path,
                batch_size_s=60,
            )
            
            self.progress_updated.emit("解析结果...", 80)
            
            # 解析结果
            segments: List[SpeakerSegment] = []
            
            if result and len(result) > 0:
                result_data = result[0]
                
                if "sentence_info" in result_data:
                    for seg in result_data["sentence_info"]:
                        spk_id = seg.get("spk_id")
                        if spk_id is not None:
                            speaker_id = f"S{spk_id + 1}" if isinstance(spk_id, int) else str(spk_id)
                            start_time = seg.get("start", 0) / 1000.0
                            end_time = seg.get("end", 0) / 1000.0
                            
                            segments.append(SpeakerSegment(
                                speaker_id=speaker_id,
                                start_time=start_time,
                                end_time=end_time
                            ))
            
            self.progress_updated.emit("话者分离完成", 100)
            self.diarization_complete.emit(segments)
            
        except ImportError as e:
            self.diarization_failed.emit(f"FunASR 未安装: {str(e)}")
        except Exception as e:
            import traceback
            self.diarization_failed.emit(f"话者分离失败: {str(e)}\n{traceback.format_exc()}")


class DiarizationEngine(QObject):
    """
    话者分离引擎
    
    注意：在 FunASR 架构中，话者分离已集成到 ASREngine 中，
    此类保留用于向后兼容和独立话者分离场景。
    """
    
    diarization_complete = Signal(list)  # 返回 SpeakerSegment 列表
    diarization_failed = Signal(str)  # 错误信息
    progress_updated = Signal(str, int)  # (stage, percentage)
    
    def __init__(self, model_path: Optional[str] = None):
        """
        初始化话者分离引擎
        
        Args:
            model_path: FunASR speech_campplus 模型路径
        """
        super().__init__()
        self.model_path = model_path
        self._worker: Optional[DiarizationWorker] = None
        self._available: Optional[bool] = None
    
    def diarize(self, audio_path: str) -> None:
        """
        执行话者分离
        
        Args:
            audio_path: 音频文件路径
        """
        if not os.path.exists(audio_path):
            self.diarization_failed.emit(f"音频文件不存在: {audio_path}")
            return
        
        self._worker = DiarizationWorker(audio_path, self.model_path)
        self._worker.progress_updated.connect(self.progress_updated.emit)
        self._worker.diarization_complete.connect(self._on_complete)
        self._worker.diarization_failed.connect(self._on_failed)
        self._worker.start()
    
    def _on_complete(self, segments: list):
        """处理完成"""
        self.diarization_complete.emit(segments)
    
    def _on_failed(self, error: str):
        """处理失败"""
        self.diarization_failed.emit(error)
    
    def is_available(self) -> bool:
        """
        检查话者分离功能是否可用
        
        Returns:
            True 如果模型路径存在（延迟检查 FunASR 到实际使用时）
        """
        if self._available is not None:
            return self._available
        
        # 只检查模型路径是否存在，不在启动时导入 funasr
        # FunASR 的导入延迟到实际使用时（在 DiarizationWorker.run 中）
        if self.model_path and os.path.exists(self.model_path):
            self._available = True
        else:
            self._available = False
        
        return self._available
    
    def stop(self) -> None:
        """停止当前任务"""
        if self._worker and self._worker.isRunning():
            self._worker.terminate()
            self._worker.wait()
