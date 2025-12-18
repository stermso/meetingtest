"""转写记录管理器"""
import json
import os
import uuid
from datetime import datetime
from typing import Optional

from src.data.models import TranscriptionRecord, MeetingSummary, RecordSummary, TranscriptSegment


class RecordManager:
    """转写记录管理"""
    
    def __init__(self, data_dir: str):
        """
        初始化记录管理器
        
        Args:
            data_dir: 记录存储目录
        """
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
    
    def save_record(self, record: TranscriptionRecord) -> str:
        """
        保存转写记录
        
        Args:
            record: 转写记录
            
        Returns:
            记录 ID
        """
        if not record.id:
            record.id = str(uuid.uuid4())
        
        record_path = os.path.join(self.data_dir, f"{record.id}.json")
        
        data = {
            'id': record.id,
            'filename': record.filename,
            'created_at': record.created_at.isoformat(),
            'transcript': record.transcript,
            'duration_seconds': record.duration_seconds,
            'summary': self._summary_to_dict(record.summary) if record.summary else None,
            'audio_path': record.audio_path,
            'segments': [self._segment_to_dict(seg) for seg in record.segments],
            'is_modified': record.is_modified
        }
        
        with open(record_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        return record.id
    
    def load_record(self, record_id: str) -> Optional[TranscriptionRecord]:
        """
        加载指定记录
        
        Args:
            record_id: 记录 ID
            
        Returns:
            转写记录，如果不存在返回 None
        """
        record_path = os.path.join(self.data_dir, f"{record_id}.json")
        
        if not os.path.exists(record_path):
            return None
        
        try:
            with open(record_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return TranscriptionRecord(
                id=data['id'],
                filename=data['filename'],
                created_at=datetime.fromisoformat(data['created_at']),
                transcript=data['transcript'],
                duration_seconds=data.get('duration_seconds', 0.0),
                summary=self._dict_to_summary(data.get('summary')),
                audio_path=data.get('audio_path', ''),
                segments=[self._dict_to_segment(seg) for seg in data.get('segments', [])],
                is_modified=data.get('is_modified', False)
            )
        except (json.JSONDecodeError, KeyError, ValueError):
            return None
    
    def list_records(self) -> list[RecordSummary]:
        """
        列出所有记录摘要
        
        Returns:
            记录摘要列表，按创建时间倒序排列
        """
        records = []
        
        for filename in os.listdir(self.data_dir):
            if not filename.endswith('.json'):
                continue
            
            record_path = os.path.join(self.data_dir, filename)
            try:
                with open(record_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 检查是否有说话人信息
                segments = data.get('segments', [])
                has_speakers = any(seg.get('speaker_id') for seg in segments)
                
                records.append(RecordSummary(
                    id=data['id'],
                    filename=data['filename'],
                    created_at=datetime.fromisoformat(data['created_at']),
                    has_summary=data.get('summary') is not None,
                    has_speakers=has_speakers
                ))
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
        
        # 按创建时间倒序排列
        records.sort(key=lambda r: r.created_at, reverse=True)
        return records
    
    def delete_record(self, record_id: str) -> bool:
        """
        删除指定记录
        
        Args:
            record_id: 记录 ID
            
        Returns:
            删除是否成功
        """
        record_path = os.path.join(self.data_dir, f"{record_id}.json")
        
        if not os.path.exists(record_path):
            return False
        
        try:
            os.remove(record_path)
            return True
        except OSError:
            return False
    
    def _summary_to_dict(self, summary: MeetingSummary) -> dict:
        """将 MeetingSummary 转换为字典"""
        return {
            'overview': summary.overview,
            'key_decisions': summary.key_decisions,
            'action_items': summary.action_items,
            'risks_and_suggestions': summary.risks_and_suggestions
        }
    
    def _dict_to_summary(self, data: Optional[dict]) -> Optional[MeetingSummary]:
        """将字典转换为 MeetingSummary"""
        if not data:
            return None
        
        return MeetingSummary(
            overview=data.get('overview', ''),
            key_decisions=data.get('key_decisions', []),
            action_items=data.get('action_items', []),
            risks_and_suggestions=data.get('risks_and_suggestions', [])
        )
    
    def _segment_to_dict(self, segment: TranscriptSegment) -> dict:
        """将 TranscriptSegment 转换为字典"""
        return {
            'id': segment.id,
            'text': segment.text,
            'start_time': segment.start_time,
            'end_time': segment.end_time,
            'speaker_id': segment.speaker_id,
            'is_edited': segment.is_edited
        }
    
    def _dict_to_segment(self, data: dict) -> TranscriptSegment:
        """将字典转换为 TranscriptSegment"""
        return TranscriptSegment(
            id=data.get('id', ''),
            text=data.get('text', ''),
            start_time=data.get('start_time', 0.0),
            end_time=data.get('end_time', 0.0),
            speaker_id=data.get('speaker_id'),
            is_edited=data.get('is_edited', False)
        )
