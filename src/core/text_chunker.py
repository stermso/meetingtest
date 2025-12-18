"""长文本分段处理器"""


class TextChunker:
    """长文本分段处理器，将文本分割为适合 LLM 处理的段落"""
    
    def __init__(self, max_chunk_size: int = 3000):
        """
        初始化分段器
        
        Args:
            max_chunk_size: 每个段落的最大字符数，默认 3000
        """
        self.max_chunk_size = max_chunk_size
    
    def split(self, text: str) -> list[str]:
        """
        将文本分割为多个段落
        
        Args:
            text: 要分割的文本
            
        Returns:
            分割后的段落列表
        """
        if not text:
            return []
        
        # 如果文本长度不超过最大值，直接返回
        if len(text) <= self.max_chunk_size:
            return [text]
        
        chunks = []
        remaining = text
        
        while remaining:
            if len(remaining) <= self.max_chunk_size:
                chunks.append(remaining)
                break
            
            # 找到最佳分割点
            split_point = self._find_split_point(remaining, self.max_chunk_size)
            chunks.append(remaining[:split_point])
            remaining = remaining[split_point:]
        
        return chunks
    
    def _find_split_point(self, text: str, max_len: int) -> int:
        """
        找到最佳分割点（优先在句号或换行处分割）
        
        Args:
            text: 要分割的文本
            max_len: 最大长度
            
        Returns:
            分割点位置
        """
        if len(text) <= max_len:
            return len(text)
        
        # 在 max_len 范围内查找最后一个句号或换行
        search_text = text[:max_len]
        
        # 优先查找中文句号
        last_period = search_text.rfind('。')
        if last_period > 0:
            return last_period + 1
        
        # 其次查找换行符
        last_newline = search_text.rfind('\n')
        if last_newline > 0:
            return last_newline + 1
        
        # 查找英文句号
        last_dot = search_text.rfind('. ')
        if last_dot > 0:
            return last_dot + 2
        
        # 如果都没找到，在 max_len 处强制分割
        return max_len
