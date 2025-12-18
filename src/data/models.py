"""数据模型定义"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
import uuid


class ProcessingStage(Enum):
    """处理阶段枚举"""
    IDLE = "idle"
    PREPROCESSING = "preprocessing"
    DIARIZING = "diarizing"  # 话者分离阶段
    TRANSCRIBING = "transcribing"
    MERGING = "merging"  # 合并阶段
    SUMMARIZING = "summarizing"
    COMPLETE = "complete"
    ERROR = "error"


@dataclass
class ASRSegment:
    """ASR 识别片段"""
    text: str
    start_time: float  # 开始时间（秒）
    end_time: float  # 结束时间（秒）


@dataclass
class SpeakerSegment:
    """话者分离片段"""
    speaker_id: str  # 说话人标识，如 "S1", "S2"
    start_time: float  # 开始时间（秒）
    end_time: float  # 结束时间（秒）


@dataclass
class TranscriptSegment:
    """转录片段（合并后的完整片段）"""
    id: str  # 唯一标识
    text: str  # 文本内容
    start_time: float  # 开始时间（秒）
    end_time: float  # 结束时间（秒）
    speaker_id: Optional[str] = None  # 说话人标识（可选）
    is_edited: bool = False  # 是否被编辑过
    
    @staticmethod
    def create(text: str, start_time: float, end_time: float, 
               speaker_id: Optional[str] = None) -> 'TranscriptSegment':
        """创建新的转录片段"""
        return TranscriptSegment(
            id=str(uuid.uuid4()),
            text=text,
            start_time=start_time,
            end_time=end_time,
            speaker_id=speaker_id
        )
    
    def format_timestamp(self) -> str:
        """格式化时间戳为 [HH:MM:SS - HH:MM:SS]"""
        start = self._seconds_to_hms(self.start_time)
        end = self._seconds_to_hms(self.end_time)
        return f"[{start} - {end}]"
    
    def _seconds_to_hms(self, seconds: float) -> str:
        """将秒数转换为 HH:MM:SS 格式"""
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        return f"{h:02d}:{m:02d}:{s:02d}"
    
    def format_display(self, show_timestamp: bool = True, show_speaker: bool = True) -> str:
        """格式化显示文本"""
        parts = []
        if show_timestamp:
            parts.append(self.format_timestamp())
        if show_speaker and self.speaker_id:
            parts.append(f"{self.speaker_id}：")
        parts.append(self.text)
        return " ".join(parts) if show_timestamp else "".join(parts)


@dataclass
class MeetingSummary:
    """会议总结数据模型"""
    overview: str  # 会议整体摘要
    key_decisions: list[str] = field(default_factory=list)  # 关键决策
    action_items: list[str] = field(default_factory=list)  # 待办列表
    risks_and_suggestions: list[str] = field(default_factory=list)  # 风险与建议


@dataclass
class TranscriptionRecord:
    """转写记录数据模型"""
    id: str
    filename: str
    created_at: datetime
    transcript: str  # 纯文本转录（向后兼容）
    summary: Optional[MeetingSummary] = None
    duration_seconds: float = 0.0
    audio_path: str = ""  # 原始音频文件路径
    segments: list[TranscriptSegment] = field(default_factory=list)  # 带时间戳的片段
    is_modified: bool = False  # 是否被修改过


@dataclass
class RecordSummary:
    """记录摘要（用于列表显示）"""
    id: str
    filename: str
    created_at: datetime
    has_summary: bool
    has_speakers: bool = False  # 是否包含说话人信息


@dataclass
class AppConfig:
    """应用配置数据模型"""
    theme: str = "light"
    language: str = "zh"
    last_export_dir: str = ""
    enable_diarization: bool = False  # 是否启用话者分离
    enable_timestamps: bool = True  # 是否显示时间戳
    follow_mode: bool = True  # 是否启用跟随模式
