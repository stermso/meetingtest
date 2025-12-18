"""ASR 语音识别引擎 - 基于 FunASR"""
import os
from typing import Optional, List, Dict, Any
from PySide6.QtCore import QObject, Signal, QThread

from src.data.models import ASRSegment, TranscriptSegment


class ASRWorker(QThread):
    """ASR 工作线程 - FunASR 实现（两阶段处理：ASR + 说话人分离）"""
    
    segment_recognized = Signal(str)  # 识别到新片段（文本）
    segments_recognized = Signal(list)  # 识别到的 TranscriptSegment 列表
    progress_updated = Signal(str, int)  # (stage, percentage)
    transcription_complete = Signal(str, list)  # (完整转写文本, TranscriptSegment 列表)
    transcription_failed = Signal(str)  # 错误信息
    transcription_stopped = Signal(str, list)  # (部分文本, 部分 TranscriptSegment 列表)
    
    def __init__(self, models_dir: str, audio_path: str, enable_diarization: bool = True):
        super().__init__()
        self.models_dir = models_dir
        self.audio_path = audio_path
        self.enable_diarization = enable_diarization
        self._asr_model = None
        self._diar_model = None
        self._stop_requested = False
    
    def run(self):
        """执行语音识别（一体化处理：ASR + 说话人分离）"""
        try:
            self.progress_updated.emit("加载模型", 0)
            
            # 延迟导入，避免启动时加载
            from funasr import AutoModel
            
            # 构建模型路径
            asr_model_path = os.path.join(self.models_dir, "speech_paraformer-large-vad-punc_asr_nat-zh-cn-16k-common-vocab8404-pytorch")
            vad_model_path = os.path.join(self.models_dir, "speech_fsmn_vad_zh-cn-16k-common-pytorch")
            punc_model_path = os.path.join(self.models_dir, "punc_ct-transformer_cn-en-common-vocab471067-large")
            # 说话人验证模型（用于说话人分离）
            spk_model_path = os.path.join(self.models_dir, "speech_campplus_sv_zh-cn_16k-common")
            
            # 检查模型路径
            if not os.path.exists(asr_model_path):
                self.transcription_failed.emit(f"ASR 模型不存在: {asr_model_path}")
                return
            
            self.progress_updated.emit("加载 FunASR 模型", 10)
            
            # 构建模型参数
            model_kwargs = {
                "model": asr_model_path,
                "vad_model": vad_model_path if os.path.exists(vad_model_path) else None,
                "punc_model": punc_model_path if os.path.exists(punc_model_path) else None,
                "device": "cpu",
                "disable_update": True,
            }
            
            # 如果启用说话人分离，添加说话人模型
            if self.enable_diarization and os.path.exists(spk_model_path):
                model_kwargs["spk_model"] = spk_model_path
            
            self._asr_model = AutoModel(**model_kwargs)
            
            self.progress_updated.emit("开始识别", 20)
            
            # 执行推理（一次性完成 ASR + 说话人分离）
            result = self._asr_model.generate(
                input=self.audio_path,
                batch_size_s=60,
                use_itn=True,
                merge_vad=True,
                stream=False
            )
            
            if self._stop_requested:
                self.transcription_stopped.emit("", [])
                return
            
            self.progress_updated.emit("解析结果", 80)
            
            # 解析结果
            all_text_segments: List[str] = []
            all_transcript_segments: List[TranscriptSegment] = []
            
            if result and len(result) > 0:
                result_data = result[0]
                
                if "sentence_info" in result_data:
                    for seg in result_data["sentence_info"]:
                        text = seg.get("text", "").strip()
                        text = self._clean_sensevoice_text(text)
                        if not text:
                            continue
                        
                        # 获取说话人信息
                        speaker_id = None
                        if self.enable_diarization:
                            spk_id = seg.get("spk") if seg.get("spk") is not None else seg.get("spk_id")
                            if spk_id is not None:
                                speaker_id = f"S{spk_id + 1}" if isinstance(spk_id, int) else str(spk_id)
                        
                        # 获取时间戳（毫秒转秒）
                        start_time = seg.get("start", 0) / 1000.0
                        end_time = seg.get("end", 0) / 1000.0
                        
                        transcript_seg = TranscriptSegment.create(
                            text=text,
                            start_time=start_time,
                            end_time=end_time,
                            speaker_id=speaker_id
                        )
                        all_transcript_segments.append(transcript_seg)
                        all_text_segments.append(text)
                        
                        self.segment_recognized.emit(text)
                        
                        if self._stop_requested:
                            partial_transcript = '\n'.join(all_text_segments)
                            self.transcription_stopped.emit(partial_transcript, all_transcript_segments)
                            return
                else:
                    # 回退：只有纯文本结果
                    text = result_data.get("text", "").strip()
                    text = self._clean_sensevoice_text(text)
                    if text:
                        all_text_segments.append(text)
                        transcript_seg = TranscriptSegment.create(
                            text=text,
                            start_time=0.0,
                            end_time=0.0,
                            speaker_id=None
                        )
                        all_transcript_segments.append(transcript_seg)
                        self.segment_recognized.emit(text)
            
            # 发送片段列表
            self.segments_recognized.emit(all_transcript_segments)
            
            # 组合完整文本
            full_transcript = '\n'.join(all_text_segments)
            
            self.progress_updated.emit("完成", 100)
            self.transcription_complete.emit(full_transcript, all_transcript_segments)
            
        except ImportError as e:
            self.transcription_failed.emit(f"FunASR 未安装，请运行: pip install -U funasr\n错误: {str(e)}")
        except Exception as e:
            import traceback
            self.transcription_failed.emit(f"识别失败: {str(e)}\n{traceback.format_exc()}")
    
    def _parse_asr_result(self, result) -> List[Dict[str, Any]]:
        """解析 ASR 结果，返回片段列表"""
        segments = []
        
        if not result or len(result) == 0:
            return segments
        
        result_data = result[0]
        
        if "sentence_info" in result_data:
            for seg in result_data["sentence_info"]:
                text = seg.get("text", "").strip()
                text = self._clean_sensevoice_text(text)
                if not text:
                    continue
                
                segments.append({
                    'text': text,
                    'start': seg.get("start", 0) / 1000.0,
                    'end': seg.get("end", 0) / 1000.0,
                })
        else:
            # 回退：只有纯文本
            text = result_data.get("text", "").strip()
            text = self._clean_sensevoice_text(text)
            if text:
                segments.append({
                    'text': text,
                    'start': 0.0,
                    'end': 0.0,
                })
        
        return segments
    
    def _parse_diarization_result(self, result) -> Dict[float, int]:
        """解析说话人分离结果，返回时间->说话人映射
        
        ModelScope pipeline 返回格式:
        {'text': '0 � 4230 spk0\n4230 - 8460 spk1\n...', 'labels': [...]}
        或
        {'sentence_info': [...], ...}
        """
        speaker_map = {}
        
        if not result:
            return speaker_map
        
        # 如果是列表，取第一个
        if isinstance(result, list) and len(result) > 0:
            result_data = result[0]
        else:
            result_data = result
        
        # 处理 ModelScope pipeline 的 text 格式输出
        if isinstance(result_data, dict) and "text" in result_data:
            text_output = result_data["text"]
            # 解析格式: "start - end speaker\n..."
            for line in text_output.strip().split('\n'):
                line = line.strip()
                if not line:
                    continue
                try:
                    # 格式: "0 - 4230 spk0" 或 "0 4230 spk0"
                    parts = line.replace(' - ', ' ').split()
                    if len(parts) >= 3:
                        start_ms = float(parts[0])
                        end_ms = float(parts[1])
                        spk_label = parts[2]
                        
                        # 转换为秒
                        start_time = start_ms / 1000.0
                        end_time = end_ms / 1000.0
                        
                        # 提取说话人编号
                        spk_id = spk_label.replace('spk', '').replace('speaker', '')
                        try:
                            spk_id = int(spk_id)
                        except ValueError:
                            spk_id = spk_label
                        
                        speaker_map[start_time] = (end_time, spk_id)
                except (ValueError, IndexError) as e:
                    continue
        
        # 处理 sentence_info 或 segments 格式
        elif isinstance(result_data, dict):
            segments_key = "sentence_info" if "sentence_info" in result_data else "segments"
            
            if segments_key in result_data:
                for seg in result_data[segments_key]:
                    # 获取说话人 ID
                    spk_id = seg.get("spk") if seg.get("spk") is not None else seg.get("spk_id")
                    if spk_id is None:
                        spk_id = seg.get("speaker")
                    
                    if spk_id is not None:
                        start_time = seg.get("start", 0)
                        # 如果是毫秒，转换为秒
                        if start_time > 1000:
                            start_time = start_time / 1000.0
                        
                        end_time = seg.get("end", 0)
                        if end_time > 1000:
                            end_time = end_time / 1000.0
                        
                        speaker_map[start_time] = (end_time, spk_id)
        
        return speaker_map
    
    def _find_speaker(self, start_time: float, end_time: float, speaker_map: Dict) -> Optional[str]:
        """根据时间段查找说话人"""
        if not speaker_map:
            return None
        
        # 查找与当前片段重叠最多的说话人
        best_speaker = None
        best_overlap = 0.0
        
        for spk_start, (spk_end, spk_id) in speaker_map.items():
            # 计算重叠
            overlap_start = max(start_time, spk_start)
            overlap_end = min(end_time, spk_end)
            overlap = max(0, overlap_end - overlap_start)
            
            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = spk_id
        
        if best_speaker is not None:
            if isinstance(best_speaker, int):
                return f"S{best_speaker + 1}"
            return str(best_speaker)
        
        return None
    
    def _create_segment(self, seg_data: Dict, speaker_id: Optional[str]) -> TranscriptSegment:
        """创建 TranscriptSegment"""
        return TranscriptSegment.create(
            text=seg_data['text'],
            start_time=seg_data['start'],
            end_time=seg_data['end'],
            speaker_id=speaker_id
        )
    
    def stop(self):
        """请求停止转录"""
        self._stop_requested = True
    
    @staticmethod
    def _clean_sensevoice_text(text: str) -> str:
        """
        清理 SenseVoiceSmall 输出的特殊标签
        
        SenseVoiceSmall 输出格式如：
        < | zh | > < | NEUTRAL | > < | S pe ech | > < | withi tn | >实际文本内容
        
        需要移除这些标签，只保留实际文本
        """
        import re
        
        # 移除 < | xxx | > 格式的标签
        text = re.sub(r'<\s*\|\s*[^|]+\s*\|\s*>', '', text)
        
        # 移除多余的空格
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text


class ASREngine(QObject):
    """FunASR 语音识别引擎（集成 ASR + VAD + 标点 + 话者分离）"""
    
    segment_recognized = Signal(str)  # 识别到新片段（文本）
    segments_recognized = Signal(list)  # 识别到的 TranscriptSegment 列表
    progress_updated = Signal(str, int)  # (stage, percentage)
    transcription_complete = Signal(str, list)  # (完整转写文本, TranscriptSegment 列表)
    transcription_failed = Signal(str)  # 错误信息
    transcription_stopped = Signal(str, list)  # (部分文本, 部分 TranscriptSegment 列表)
    
    def __init__(self, models_dir: str):
        """
        初始化 FunASR 引擎
        
        Args:
            models_dir: 模型目录路径，包含以下子目录：
                - SenseVoiceSmall: ASR 模型
                - speech_fsmn_vad_zh-cn-16k-common-pytorch: VAD 模型
                - punc_ct-transformer_cn-en-common-vocab471067-large: 标点模型
                - speech_campplus_sv_zh-cn_16k-common: 说话人识别模型
        """
        super().__init__()
        self.models_dir = models_dir
        self._worker: Optional[ASRWorker] = None
    
    def transcribe(self, audio_path: str, enable_diarization: bool = True) -> None:
        """
        执行语音识别（一体化处理）
        
        FunASR 会同时完成：
        1. VAD 语音活动检测
        2. ASR 语音识别
        3. 标点恢复
        4. 话者分离（如果启用）
        
        Args:
            audio_path: 音频文件路径
            enable_diarization: 是否启用话者分离
        """
        if not os.path.exists(audio_path):
            self.transcription_failed.emit(f"音频文件不存在: {audio_path}")
            return
        
        if not os.path.exists(self.models_dir):
            self.transcription_failed.emit(f"模型目录不存在: {self.models_dir}")
            return
        
        # 创建并启动工作线程
        self._worker = ASRWorker(self.models_dir, audio_path, enable_diarization)
        self._worker.segment_recognized.connect(self.segment_recognized)
        self._worker.segments_recognized.connect(self.segments_recognized)
        self._worker.progress_updated.connect(self.progress_updated)
        self._worker.transcription_complete.connect(self._on_transcription_complete)
        self._worker.transcription_failed.connect(self.transcription_failed)
        self._worker.transcription_stopped.connect(self._on_transcription_stopped)
        self._worker.start()
    
    def _on_transcription_complete(self, text: str, segments: list):
        """处理转录完成"""
        self.transcription_complete.emit(text, segments)
    
    def _on_transcription_stopped(self, text: str, segments: list):
        """处理转录停止"""
        self.transcription_stopped.emit(text, segments)
    
    def is_running(self) -> bool:
        """检查是否正在运行"""
        return self._worker is not None and self._worker.isRunning()
    
    def stop_transcription(self) -> None:
        """停止当前转录过程"""
        if self._worker and self._worker.isRunning():
            self._worker.stop()
    
    @staticmethod
    def combine_segments(segments: list[str]) -> str:
        """
        组合多个片段为完整文本
        
        Args:
            segments: 文本片段列表
            
        Returns:
            组合后的完整文本
        """
        return '\n'.join(segments)
