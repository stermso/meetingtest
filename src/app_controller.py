"""应用控制器 - 集成所有组件"""
import os
from datetime import datetime
from typing import Optional

from PySide6.QtCore import QObject, Slot

from src.ui.main_window import MainWindow
from src.core.audio_processor import AudioProcessor
from src.core.asr_engine import ASREngine
from src.core.llm_engine import LLMEngine
from src.core.text_chunker import TextChunker
from src.core.diarization_engine import DiarizationEngine
from src.core.segment_merger import SegmentMerger
from src.data.record_manager import RecordManager
from src.data.model_manager import ModelManager
from src.data.config_manager import ConfigManager
from src.data.models import (
    TranscriptionRecord, MeetingSummary, ProcessingStage,
    ASRSegment, SpeakerSegment, TranscriptSegment
)


class AppController(QObject):
    """应用控制器，连接 UI 和核心服务"""
    
    def __init__(
        self,
        window: MainWindow,
        model_manager: ModelManager,
        config_manager: ConfigManager,
        records_dir: str
    ):
        super().__init__()
        
        self._window = window
        self._model_manager = model_manager
        self._config_manager = config_manager
        
        # 初始化核心服务
        self._audio_processor: Optional[AudioProcessor] = None
        self._asr_engine: Optional[ASREngine] = None
        self._llm_engine: Optional[LLMEngine] = None
        self._diarization_engine: Optional[DiarizationEngine] = None
        self._segment_merger = SegmentMerger()
        self._text_chunker = TextChunker(max_chunk_size=3000)
        self._record_manager = RecordManager(records_dir)
        
        # 状态
        self._current_file: str = ""
        self._current_audio_path: str = ""  # 处理后的音频路径
        self._current_transcript: str = ""
        self._current_asr_segments: list[ASRSegment] = []
        self._current_speaker_segments: list[SpeakerSegment] = []
        self._current_transcript_segments: list[TranscriptSegment] = []
        self._chunk_summaries: list[str] = []
        self._processing_stage = ProcessingStage.IDLE
        self._enable_diarization = False
        self._enable_timestamps = True
        self._follow_mode = True
        
        self._setup_connections()
        self._init_engines()
    
    def _setup_connections(self):
        """设置信号连接"""
        # 文件上传
        self._window.task_area.file_uploaded.connect(self._on_file_uploaded)
        
        # 总结请求
        self._window.task_area.summarize_requested.connect(self._on_summarize_requested)
        
        # 重新转录请求
        self._window.task_area.retranscribe_requested.connect(self._on_retranscribe_requested)
        
        # 转录另一个音频请求
        self._window.task_area.new_audio_requested.connect(self._on_new_audio_requested)
        
        # 停止总结请求
        self._window.task_area.stop_summary_requested.connect(self._on_stop_summary_requested)
        
        # 停止转录请求
        self._window.task_area.stop_transcription_requested.connect(self._on_stop_transcription_requested)
        
        # 转录中新建转录请求
        self._window.task_area.new_audio_in_progress_requested.connect(self._on_new_audio_in_progress_requested)
        
        # 记录视图
        self._window.records_view.record_selected.connect(self._on_record_selected)
        self._window.records_view.record_deleted.connect(self._on_record_deleted)
        self._window.records_view.refresh_requested.connect(self._refresh_records)
        
        # 设置视图
        self._window.settings_entered.connect(self._on_settings_entered)
        self._window.settings_view.device_changed.connect(self._on_device_changed)
        self._window.settings_view.llm_model_changed.connect(self._on_llm_model_changed)
        self._window.settings_view.diarization_changed.connect(self._on_diarization_changed)
        self._window.settings_view.timestamps_changed.connect(self._on_timestamps_changed)
        self._window.settings_view.follow_mode_changed.connect(self._on_follow_mode_changed)
        
        # 结果面板
        self._window.result_panel.transcript_edited.connect(self._on_transcript_edited)
    
    def _init_engines(self):
        """初始化引擎"""
        # 初始化音频处理器
        self._audio_processor = AudioProcessor()
        self._audio_processor.processing_complete.connect(self._on_audio_processed)
        self._audio_processor.processing_failed.connect(self._on_processing_error)
        
        # 初始化 ASR 引擎（FunASR 一体化处理）
        # FunASR 需要 models/iic 目录
        funasr_models_dir = self._model_manager.get_funasr_models_dir()
        if funasr_models_dir:
            self._asr_engine = ASREngine(funasr_models_dir)
            self._asr_engine.segment_recognized.connect(self._on_segment_recognized)
            self._asr_engine.progress_updated.connect(self._on_asr_progress)
            self._asr_engine.transcription_complete.connect(self._on_transcription_complete)
            self._asr_engine.transcription_failed.connect(self._on_processing_error)
            self._asr_engine.transcription_stopped.connect(self._on_transcription_stopped)
        
        # LLM 引擎延迟初始化（点击生成总结时才加载）
        # 不在启动时扫描模型目录
        
        # 初始化话者分离引擎
        diarization_path = self._model_manager.get_diarization_path()
        self._diarization_engine = DiarizationEngine(diarization_path)
        self._diarization_engine.diarization_complete.connect(self._on_diarization_complete)
        self._diarization_engine.diarization_failed.connect(self._on_diarization_failed)
        self._diarization_engine.progress_updated.connect(self._on_diarization_progress)
        
        # 初始化设置视图的模型列表
        self._init_settings_view()
        
        # 加载配置
        self._load_settings()
    
    @Slot(str)
    def _on_file_uploaded(self, file_path: str):
        """处理文件上传"""
        self._current_file = file_path
        self._current_transcript = ""
        self._chunk_summaries = []
        
        # 切换到进度视图
        self._window.task_area.show_progress_view()
        self._window.task_area.update_progress("预处理音频...", 0)
        
        # 开始音频预处理
        self._processing_stage = ProcessingStage.PREPROCESSING
        self._audio_processor.process(file_path)
    
    @Slot(str)
    def _on_audio_processed(self, processed_path: str):
        """音频预处理完成"""
        self._current_audio_path = processed_path
        
        if not self._asr_engine:
            self._on_processing_error("ASR 引擎未初始化，请检查 FunASR 模型")
            return
        
        # 开始语音识别（FunASR 一体化处理，包含话者分离）
        self._processing_stage = ProcessingStage.TRANSCRIBING
        self._asr_engine.transcribe(processed_path, enable_diarization=self._enable_diarization)
    
    @Slot(str)
    def _on_segment_recognized(self, text: str):
        """识别到新片段"""
        self._window.task_area.append_transcript_text(text)
        self._window.result_panel.append_transcript(text)
    
    @Slot(str, int)
    def _on_asr_progress(self, stage: str, progress: int):
        """ASR 进度更新"""
        self._window.task_area.update_progress(stage, progress)
    
    @Slot(str, list)
    def _on_transcription_complete(self, transcript: str, transcript_segments: list):
        """转写完成（FunASR 一体化处理，已包含话者分离结果）"""
        self._current_transcript = transcript
        # FunASR 直接返回 TranscriptSegment 列表（已包含时间戳和说话人信息）
        self._current_transcript_segments = transcript_segments
        
        # FunASR 已经完成了所有处理，直接完成
        self._finalize_transcription()
    
    def _ensure_llm_engine(self) -> bool:
        """确保 LLM 引擎已初始化，返回是否成功"""
        if self._llm_engine:
            return True
        
        # 延迟初始化 LLM 引擎
        selected_model = self._config_manager.get('llm_model', None)
        llm_path = self._model_manager.get_llm_path(selected_model)
        
        if not llm_path:
            self._window.show_error("错误", "未找到 LLM 模型，请将模型文件放到 models/llm 目录")
            return False
        
        self._llm_engine = LLMEngine(llm_path, use_gpu=False)
        self._llm_engine.token_generated.connect(self._on_token_generated)
        self._llm_engine.generation_complete.connect(self._on_generation_complete)
        self._llm_engine.generation_failed.connect(self._on_processing_error)
        self._llm_engine.generation_stopped.connect(self._on_generation_stopped)
        return True
    
    @Slot()
    def _on_summarize_requested(self):
        """处理总结请求"""
        if not self._current_transcript:
            self._window.show_error("错误", "没有可用的转写文本")
            return
        
        # 延迟初始化 LLM 引擎
        if not self._ensure_llm_engine():
            return
        
        self._processing_stage = ProcessingStage.SUMMARIZING
        self._window.task_area.set_summary_generating(True)
        self._chunk_summaries = []
        
        # 分段处理
        chunks = self._text_chunker.split(self._current_transcript)
        
        if len(chunks) == 1:
            # 单段直接生成最终总结
            self._llm_engine.generate_final_summary([self._current_transcript])
        else:
            # 多段先生成各段摘要
            self._pending_chunks = chunks
            self._process_next_chunk()
    
    def _process_next_chunk(self):
        """处理下一个文本段"""
        if hasattr(self, '_pending_chunks') and self._pending_chunks:
            chunk = self._pending_chunks.pop(0)
            self._llm_engine.summarize_chunk(chunk)
        else:
            # 所有段落处理完成，生成最终总结
            self._llm_engine.generate_final_summary(self._chunk_summaries)
    
    @Slot(str)
    def _on_token_generated(self, token: str):
        """LLM 生成新 token"""
        self._window.task_area.append_summary_token(token)
        self._window.result_panel.append_summary_text(token)
    
    @Slot(str)
    def _on_generation_complete(self, text: str):
        """LLM 生成完成"""
        if hasattr(self, '_pending_chunks') and self._pending_chunks:
            # 还有待处理的段落
            self._chunk_summaries.append(text)
            self._process_next_chunk()
        else:
            # 最终总结完成
            self._window.task_area.set_summary_generating(False)
            self._processing_stage = ProcessingStage.COMPLETE
            
            # 解析并显示总结
            summary = LLMEngine.parse_summary(text)
            self._window.task_area.display_summary(summary)
            self._window.result_panel.display_summary(summary)
            
            # 更新记录
            self._update_record_with_summary(summary)
    
    @Slot(str)
    def _on_processing_error(self, error: str):
        """处理错误"""
        self._processing_stage = ProcessingStage.ERROR
        self._window.task_area.set_summary_generating(False)
        self._window.show_error("处理错误", error)
    
    def _save_current_record(self):
        """保存当前记录"""
        if not self._current_transcript:
            return
        
        record = TranscriptionRecord(
            id="",
            filename=os.path.basename(self._current_file),
            created_at=datetime.now(),
            transcript=self._current_transcript,
            summary=None,
            audio_path=self._current_audio_path,
            segments=self._current_transcript_segments,
            is_modified=False
        )
        
        self._current_record_id = self._record_manager.save_record(record)
    
    def _update_record_with_summary(self, summary: MeetingSummary):
        """更新记录的总结"""
        if not hasattr(self, '_current_record_id'):
            return
        
        record = self._record_manager.load_record(self._current_record_id)
        if record:
            record.summary = summary
            self._record_manager.save_record(record)
    
    @Slot(str)
    def _on_record_selected(self, record_id: str):
        """选择历史记录"""
        record = self._record_manager.load_record(record_id)
        if record:
            self._current_transcript = record.transcript
            self._window.result_panel.display_transcript(record.transcript)
            
            if record.summary:
                self._window.result_panel.display_summary(record.summary)
            
            # 切换到主页
            self._window.navigate_to('home')
            self._window.task_area.show_summary_view()
    
    @Slot(str)
    def _on_record_deleted(self, record_id: str):
        """删除记录"""
        if self._record_manager.delete_record(record_id):
            self._refresh_records()
    
    @Slot()
    def _refresh_records(self):
        """刷新记录列表"""
        records = self._record_manager.list_records()
        self._window.records_view.set_records(records)
    
    @Slot()
    def _on_retranscribe_requested(self):
        """处理重新转录请求"""
        if not self._current_file:
            self._window.show_error("错误", "没有可用的音频文件")
            return
        
        # 清除之前的转录和总结结果
        self._current_transcript = ""
        self._chunk_summaries = []
        self._window.result_panel.reset()
        self._window.task_area.reset()
        
        # 切换到进度视图
        self._window.task_area.show_progress_view()
        self._window.task_area.update_progress("预处理音频...", 0)
        
        # 重新开始音频预处理
        self._processing_stage = ProcessingStage.PREPROCESSING
        self._audio_processor.process(self._current_file)
    
    @Slot()
    def _on_new_audio_requested(self):
        """处理转录另一个音频请求"""
        # 清除当前状态
        self._current_file = ""
        self._current_transcript = ""
        self._chunk_summaries = []
        
        # 清除显示
        self._window.result_panel.reset()
        self._window.task_area.reset()
        
        # 返回上传视图
        self._window.task_area.show_upload_view()
    
    @Slot()
    def _on_stop_summary_requested(self):
        """处理停止总结请求"""
        if self._llm_engine:
            self._llm_engine.stop_generation()
    
    @Slot(str)
    def _on_generation_stopped(self, partial_content: str):
        """处理生成被停止"""
        self._window.task_area.set_summary_generating(False)
        self._processing_stage = ProcessingStage.COMPLETE
        
        # 显示部分内容
        if partial_content:
            self._window.result_panel.display_summary_text(partial_content)
    
    @Slot()
    def _on_stop_transcription_requested(self):
        """处理停止转录请求"""
        if self._asr_engine:
            self._asr_engine.stop_transcription()
    
    @Slot(str, list)
    def _on_transcription_stopped(self, partial_transcript: str, asr_segments: list):
        """处理转录被停止"""
        self._current_transcript = partial_transcript
        self._current_asr_segments = asr_segments  # 保存部分 ASR 片段
        self._processing_stage = ProcessingStage.COMPLETE
        
        # 显示部分转写文本
        if partial_transcript:
            self._window.result_panel.display_transcript(partial_transcript)
        
        # 切换到总结视图
        self._window.task_area.show_summary_view()
    
    @Slot()
    def _on_new_audio_in_progress_requested(self):
        """处理转录中新建转录请求"""
        # 停止当前转录
        if self._asr_engine:
            self._asr_engine.stop_transcription()
        
        # 清除当前状态
        self._current_file = ""
        self._current_transcript = ""
        self._chunk_summaries = []
        
        # 清除显示
        self._window.result_panel.reset()
        self._window.task_area.reset()
        
        # 返回上传视图
        self._window.task_area.show_upload_view()
    
    def _init_settings_view(self):
        """初始化设置视图"""
        # 不在启动时扫描 LLM 模型，延迟到需要时再加载
        self._window.settings_view.set_llm_models([], None)
    
    @Slot()
    def _on_settings_entered(self):
        """进入设置页面时扫描模型列表"""
        models = self._model_manager.list_llm_models()
        current_model = self._config_manager.get('llm_model', None)
        
        # 如果没有选中的模型，使用第一个可用的
        if not current_model and models:
            current_model = models[0]
            self._config_manager.set('llm_model', current_model)
            self._config_manager.save()
        
        self._window.settings_view.set_llm_models(models, current_model)
    
    @Slot(str)
    def _on_device_changed(self, device: str):
        """处理设备变更"""
        use_gpu = device == 'gpu'
        if self._llm_engine:
            self._llm_engine.set_use_gpu(use_gpu)
    
    @Slot(str)
    def _on_llm_model_changed(self, model: str):
        """处理 LLM 模型变更"""
        if not model:
            return
        
        # 保存选择的模型
        self._config_manager.set('llm_model', model)
        self._config_manager.save()
        
        # 如果 LLM 引擎已初始化，更新模型路径
        llm_path = self._model_manager.get_llm_path(model)
        if llm_path and self._llm_engine:
            self._llm_engine.set_model_path(llm_path)
    
    @Slot(bool)
    def _on_diarization_changed(self, enabled: bool):
        """处理话者分离开关变更"""
        self._enable_diarization = enabled
        self._config_manager.set('enable_diarization', enabled)
        self._config_manager.save()
    
    @Slot(bool)
    def _on_timestamps_changed(self, enabled: bool):
        """处理时间戳显示开关变更"""
        self._enable_timestamps = enabled
        self._config_manager.set('enable_timestamps', enabled)
        self._config_manager.save()
    
    @Slot(bool)
    def _on_follow_mode_changed(self, enabled: bool):
        """处理跟随模式开关变更"""
        self._follow_mode = enabled
        self._config_manager.set('follow_mode', enabled)
        self._config_manager.save()
        self._window.result_panel.set_follow_mode(enabled)
    
    @Slot(list)
    def _on_diarization_complete(self, speaker_segments: list):
        """话者分离完成"""
        self._current_speaker_segments = speaker_segments
        self._finalize_transcription()
    
    @Slot(str)
    def _on_diarization_failed(self, error: str):
        """话者分离失败"""
        # 话者分离失败时，继续使用无说话人标识的转录
        self._current_speaker_segments = []
        self._finalize_transcription()
    
    @Slot(str, int)
    def _on_diarization_progress(self, stage: str, progress: int):
        """话者分离进度更新"""
        self._window.task_area.update_progress(stage, progress)
    
    def _finalize_transcription(self):
        """完成转录处理"""
        # FunASR 已经返回了完整的 TranscriptSegment 列表，无需再合并
        # 如果没有片段但有文本，创建一个默认片段
        if not self._current_transcript_segments and self._current_transcript:
            from src.data.models import TranscriptSegment
            self._current_transcript_segments = [
                TranscriptSegment.create(
                    text=self._current_transcript,
                    start_time=0.0,
                    end_time=0.0,
                    speaker_id=None
                )
            ]
        
        self._processing_stage = ProcessingStage.COMPLETE
        
        # 加载音频到播放器
        if self._current_audio_path:
            self._window.result_panel.load_audio(self._current_audio_path)
        
        # 显示带时间戳的片段
        if self._current_transcript_segments:
            self._window.result_panel.display_transcript_segments(
                self._current_transcript_segments,
                show_timestamps=self._enable_timestamps,
                show_speakers=self._enable_diarization
            )
        else:
            # 回退到纯文本显示
            self._window.result_panel.display_transcript(self._current_transcript)
        
        # 切换到总结视图
        self._window.task_area.show_summary_view()
        
        # 保存记录
        self._save_current_record()
    
    @Slot(str, str)
    def _on_transcript_edited(self, segment_id: str, new_text: str):
        """处理转录编辑"""
        # 更新片段文本
        for segment in self._current_transcript_segments:
            if segment.id == segment_id:
                segment.text = new_text
                segment.is_edited = True
                break
        
        # 更新记录
        if hasattr(self, '_current_record_id'):
            record = self._record_manager.load_record(self._current_record_id)
            if record:
                record.segments = self._current_transcript_segments
                record.is_modified = True
                self._record_manager.save_record(record)
    
    def _load_settings(self):
        """加载设置"""
        self._enable_diarization = self._config_manager.get('enable_diarization', False)
        self._enable_timestamps = self._config_manager.get('enable_timestamps', True)
        self._follow_mode = self._config_manager.get('follow_mode', True)
        
        # 更新设置视图
        self._window.settings_view.set_diarization(self._enable_diarization)
        self._window.settings_view.set_timestamps(self._enable_timestamps)
        self._window.settings_view.set_follow_mode(self._follow_mode)
        
        # 检查话者分离是否可用
        diarization_available = self._diarization_engine.is_available()
        self._window.settings_view.set_diarization_available(diarization_available)
