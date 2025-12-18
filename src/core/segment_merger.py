"""片段合并器 - 合并 ASR 片段和话者分离结果"""
from typing import Optional
from src.data.models import ASRSegment, SpeakerSegment, TranscriptSegment


class SegmentMerger:
    """合并 ASR 片段和话者分离结果"""
    
    def merge(
        self, 
        asr_segments: list[ASRSegment], 
        speaker_segments: list[SpeakerSegment]
    ) -> list[TranscriptSegment]:
        """
        合并 ASR 文本片段和话者分离结果
        
        合并逻辑：
        1. 按时间戳匹配：ASR 文本时间落在某个 speaker 时间段，则归属该 speaker
        2. 交叉区间自动切分
        3. 输出带 speaker + timestamp + text 的字幕块
        
        Args:
            asr_segments: ASR 识别的文本片段列表
            speaker_segments: 话者分离的说话人片段列表
            
        Returns:
            合并后的转录片段列表
        """
        if not asr_segments:
            return []
        
        if not speaker_segments:
            # 没有话者分离结果，直接转换 ASR 片段
            return [
                TranscriptSegment.create(
                    text=seg.text,
                    start_time=seg.start_time,
                    end_time=seg.end_time,
                    speaker_id=None
                )
                for seg in asr_segments
            ]
        
        result: list[TranscriptSegment] = []
        
        for asr_seg in asr_segments:
            # 检查是否跨越多个说话人
            overlapping_speakers = self._find_overlapping_speakers(
                asr_seg.start_time, asr_seg.end_time, speaker_segments
            )
            
            if len(overlapping_speakers) <= 1:
                # 单个说话人或无说话人
                speaker_id = overlapping_speakers[0].speaker_id if overlapping_speakers else None
                result.append(TranscriptSegment.create(
                    text=asr_seg.text,
                    start_time=asr_seg.start_time,
                    end_time=asr_seg.end_time,
                    speaker_id=speaker_id
                ))
            else:
                # 跨越多个说话人，需要切分
                split_segments = self._split_segment_by_speakers(asr_seg, overlapping_speakers)
                result.extend(split_segments)
        
        return result
    
    def _find_speaker_for_time(
        self, 
        start_time: float, 
        end_time: float, 
        speaker_segments: list[SpeakerSegment]
    ) -> Optional[str]:
        """
        根据时间范围找到对应的说话人
        
        使用中点时间来确定主要说话人
        """
        mid_time = (start_time + end_time) / 2
        
        for speaker_seg in speaker_segments:
            if speaker_seg.start_time <= mid_time < speaker_seg.end_time:
                return speaker_seg.speaker_id
        
        return None
    
    def _find_overlapping_speakers(
        self,
        start_time: float,
        end_time: float,
        speaker_segments: list[SpeakerSegment]
    ) -> list[SpeakerSegment]:
        """找到与给定时间范围重叠的所有说话人片段"""
        overlapping = []
        
        for speaker_seg in speaker_segments:
            # 检查是否有重叠
            if speaker_seg.start_time < end_time and speaker_seg.end_time > start_time:
                overlapping.append(speaker_seg)
        
        # 按开始时间排序
        overlapping.sort(key=lambda x: x.start_time)
        return overlapping
    
    def _split_segment_by_speakers(
        self, 
        asr_segment: ASRSegment, 
        speaker_segments: list[SpeakerSegment]
    ) -> list[TranscriptSegment]:
        """
        当 ASR 片段跨越多个说话人时，按说话人边界切分
        
        切分策略：
        1. 按说话人边界时间点切分
        2. 文本按时间比例分配
        """
        result: list[TranscriptSegment] = []
        
        total_duration = asr_segment.end_time - asr_segment.start_time
        if total_duration <= 0:
            # 无效时长，返回单个片段
            return [TranscriptSegment.create(
                text=asr_segment.text,
                start_time=asr_segment.start_time,
                end_time=asr_segment.end_time,
                speaker_id=speaker_segments[0].speaker_id if speaker_segments else None
            )]
        
        text = asr_segment.text
        text_len = len(text)
        current_pos = 0
        
        for i, speaker_seg in enumerate(speaker_segments):
            # 计算这个说话人片段在 ASR 片段中的时间范围
            seg_start = max(asr_segment.start_time, speaker_seg.start_time)
            seg_end = min(asr_segment.end_time, speaker_seg.end_time)
            
            if seg_start >= seg_end:
                continue
            
            # 计算文本分配比例
            seg_duration = seg_end - seg_start
            text_ratio = seg_duration / total_duration
            
            # 计算文本切分位置
            if i == len(speaker_segments) - 1:
                # 最后一个片段，取剩余所有文本
                seg_text = text[current_pos:]
            else:
                chars_for_segment = int(text_len * text_ratio)
                end_pos = min(current_pos + chars_for_segment, text_len)
                seg_text = text[current_pos:end_pos]
                current_pos = end_pos
            
            if seg_text.strip():  # 只添加非空文本
                result.append(TranscriptSegment.create(
                    text=seg_text.strip(),
                    start_time=seg_start,
                    end_time=seg_end,
                    speaker_id=speaker_seg.speaker_id
                ))
        
        return result if result else [TranscriptSegment.create(
            text=asr_segment.text,
            start_time=asr_segment.start_time,
            end_time=asr_segment.end_time,
            speaker_id=None
        )]
