"""LLM 文本生成引擎"""
import os
import re
from typing import Optional
from PySide6.QtCore import QObject, Signal, QThread

from src.data.models import MeetingSummary


# 摘要生成提示词模板
CHUNK_SUMMARY_PROMPT = """你是一个专业的会议记录助手。请对以下会议内容进行摘要，只提取关键信息。

【重要规则】
- 只输出会议内容相关的摘要
- 不要输出任何问候语、解释或额外说明
- 不要说"好的"、"以下是"等开场白
- 直接输出摘要内容

会议内容：
{content}

摘要："""

FINAL_SUMMARY_PROMPT = """你是一个专业的会议记录助手。请根据以下会议内容摘要，生成一份结构化的会议总结报告。

【重要规则】
- 严格按照指定格式输出，不要添加任何额外内容
- 不要输出问候语、解释、总结语或任何元评论
- 不要说"好的"、"以下是"、"希望对您有帮助"等
- 每个部分必须有实际内容，如果没有相关信息则写"无"
- 直接以"## 会议整体摘要"开头

会议摘要：
{summaries}

【输出格式】
## 会议整体摘要
[用2-3句话概述会议主要内容]

## 关键决策
- [决策1]
- [决策2]

## 待办列表
- [待办1]
- [待办2]

## 风险与建议
- [风险/建议1]
- [风险/建议2]

会议总结："""


class LLMWorker(QThread):
    """LLM 工作线程"""
    
    token_generated = Signal(str)  # 生成新 token
    generation_complete = Signal(str)  # 生成完成
    generation_failed = Signal(str)  # 生成失败
    generation_stopped = Signal(str)  # 生成被停止，返回部分内容
    
    def __init__(self, model_path: str, prompt: str, stream: bool = True, use_gpu: bool = False):
        super().__init__()
        self.model_path = model_path
        self.prompt = prompt
        self.stream = stream
        self.use_gpu = use_gpu
        self._model = None
        self._stop_requested = False
    
    def run(self):
        """执行文本生成"""
        try:
            # 延迟导入
            from llama_cpp import Llama
            
            # 加载模型
            # n_gpu_layers: 0 表示纯 CPU，-1 表示全部使用 GPU
            n_gpu_layers = -1 if self.use_gpu else 0
            self._model = Llama(
                model_path=self.model_path,
                n_ctx=4096,
                n_threads=4,
                n_gpu_layers=n_gpu_layers,
                verbose=False
            )
            
            # 停止词列表 - 检测到这些内容时停止生成
            stop_sequences = [
                "会议总结：",  # 防止重复输出
                "你是一位",  # 防止生成新的角色扮演
                "【重要规则】",  # 防止重复提示词
                "请根据",  # 防止生成新任务
                "## 财务",  # 防止生成无关内容
                "[收入]",  # 防止生成财务数据
            ]
            
            if self.stream:
                # 流式生成
                full_response = ""
                for output in self._model(
                    self.prompt,
                    max_tokens=1024,  # 减少最大 token 数
                    temperature=0.5,  # 降低温度，减少随机性
                    stream=True,
                    repeat_penalty=1.3,  # 增加重复惩罚
                    stop=stop_sequences
                ):
                    # 检查是否请求停止
                    if self._stop_requested:
                        self.generation_stopped.emit(full_response)
                        return
                    
                    token = output['choices'][0]['text']
                    full_response += token
                    self.token_generated.emit(token)
                    
                    # 检测是否应该停止
                    if self._should_stop_generation(full_response):
                        full_response = self._truncate_at_end(full_response)
                        self.generation_complete.emit(full_response)
                        return
                
                # 最终清理
                full_response = self._truncate_at_end(full_response)
                self.generation_complete.emit(full_response)
            else:
                # 非流式生成
                output = self._model(
                    self.prompt,
                    max_tokens=1024,
                    temperature=0.5,
                    repeat_penalty=1.3,
                    stop=stop_sequences
                )
                response = output['choices'][0]['text']
                response = self._truncate_at_end(response)
                self.generation_complete.emit(response)
                
        except ImportError:
            self.generation_failed.emit("llama-cpp-python 未安装，请运行: pip install llama-cpp-python")
        except Exception as e:
            self.generation_failed.emit(f"生成失败: {str(e)}")
    
    def stop(self):
        """请求停止生成"""
        self._stop_requested = True
    
    def _should_stop_generation(self, text: str) -> bool:
        """检测是否应该停止生成"""
        # 检测重复的会议总结标题
        if text.count("## 会议整体摘要") >= 2:
            return True
        # 检测无关内容开始
        stop_markers = [
            "你是一位", "请根据以下", "【重要规则】", 
            "## 财务", "[收入]", "会议总结：本次"
        ]
        for marker in stop_markers:
            if marker in text:
                return True
        return False
    
    def _truncate_at_end(self, text: str) -> str:
        """截断末尾的无关内容"""
        # 找到最后一个有效的列表项或段落
        lines = text.strip().split('\n')
        valid_lines = []
        
        for line in lines:
            stripped = line.strip()
            # 检测无关内容开始
            if any(marker in stripped for marker in [
                "你是一位", "请根据", "【重要规则】", "## 财务",
                "[收入]", "[成本", "[毛利", "会议总结：本次"
            ]):
                break
            # 检测重复的标题
            if stripped.startswith("## 会议整体摘要") and valid_lines:
                if any("## 会议整体摘要" in l for l in valid_lines):
                    break
            valid_lines.append(line)
        
        return '\n'.join(valid_lines).strip()


class LLMEngine(QObject):
    """Llama.cpp LLM 推理引擎"""
    
    token_generated = Signal(str)  # 生成新 token
    generation_complete = Signal(str)  # 生成完成
    generation_failed = Signal(str)  # 生成失败
    generation_stopped = Signal(str)  # 生成被停止，返回部分内容
    
    def __init__(self, model_path: str, use_gpu: bool = False):
        """
        初始化 LLM 引擎
        
        Args:
            model_path: LLM 模型文件路径
            use_gpu: 是否使用 GPU
        """
        super().__init__()
        self.model_path = model_path
        self.use_gpu = use_gpu
        self._worker: Optional[LLMWorker] = None
    
    def set_model_path(self, model_path: str) -> None:
        """
        设置模型路径
        
        Args:
            model_path: 新的模型文件路径
        """
        self.model_path = model_path
    
    def set_use_gpu(self, use_gpu: bool) -> None:
        """
        设置是否使用 GPU
        
        Args:
            use_gpu: 是否使用 GPU
        """
        self.use_gpu = use_gpu
    
    def generate(self, prompt: str, stream: bool = True) -> None:
        """
        生成文本
        
        Args:
            prompt: 输入提示词
            stream: 是否流式输出
        """
        if not os.path.exists(self.model_path):
            self.generation_failed.emit(f"模型文件不存在: {self.model_path}")
            return
        
        self._worker = LLMWorker(self.model_path, prompt, stream, self.use_gpu)
        self._worker.token_generated.connect(self.token_generated)
        self._worker.generation_complete.connect(self.generation_complete)
        self._worker.generation_failed.connect(self.generation_failed)
        self._worker.generation_stopped.connect(self.generation_stopped)
        self._worker.start()
    
    def summarize_chunk(self, chunk: str) -> None:
        """
        生成单段摘要
        
        Args:
            chunk: 文本段落
        """
        prompt = CHUNK_SUMMARY_PROMPT.format(content=chunk)
        self.generate(prompt)
    
    def generate_final_summary(self, summaries: list[str]) -> None:
        """
        生成最终综合总结
        
        Args:
            summaries: 各段摘要列表
        """
        combined = "\n\n".join(f"摘要 {i+1}:\n{s}" for i, s in enumerate(summaries))
        prompt = FINAL_SUMMARY_PROMPT.format(summaries=combined)
        self.generate(prompt)
    
    def is_running(self) -> bool:
        """检查是否正在运行"""
        return self._worker is not None and self._worker.isRunning()
    
    def stop_generation(self) -> None:
        """停止当前生成过程"""
        if self._worker and self._worker.isRunning():
            self._worker.stop()
    
    @staticmethod
    def parse_summary(text: str) -> MeetingSummary:
        """
        解析总结文本为结构化数据
        
        Args:
            text: LLM 生成的总结文本
            
        Returns:
            MeetingSummary 对象
        """
        # 先过滤无关内容
        cleaned_text = LLMEngine._extract_summary_content(text)
        
        # 提取各部分内容
        overview = ""
        key_decisions = []
        action_items = []
        risks_and_suggestions = []
        
        # 使用正则表达式提取各部分
        overview_match = re.search(r'##\s*会议整体摘要\s*\n(.*?)(?=##|$)', cleaned_text, re.DOTALL)
        if overview_match:
            overview = overview_match.group(1).strip()
        
        decisions_match = re.search(r'##\s*关键决策\s*\n(.*?)(?=##|$)', cleaned_text, re.DOTALL)
        if decisions_match:
            key_decisions = LLMEngine._extract_list_items(decisions_match.group(1))
        
        actions_match = re.search(r'##\s*待办列表\s*\n(.*?)(?=##|$)', cleaned_text, re.DOTALL)
        if actions_match:
            action_items = LLMEngine._extract_list_items(actions_match.group(1))
        
        risks_match = re.search(r'##\s*风险与建议\s*\n(.*?)(?=##|$)', cleaned_text, re.DOTALL)
        if risks_match:
            risks_and_suggestions = LLMEngine._extract_list_items(risks_match.group(1))
        
        return MeetingSummary(
            overview=overview,
            key_decisions=key_decisions,
            action_items=action_items,
            risks_and_suggestions=risks_and_suggestions
        )
    
    @staticmethod
    def _extract_list_items(text: str) -> list[str]:
        """从文本中提取列表项"""
        items = []
        for line in text.strip().split('\n'):
            line = line.strip()
            if line.startswith('- '):
                items.append(line[2:].strip())
            elif line.startswith('* '):
                items.append(line[2:].strip())
            elif re.match(r'^\d+\.\s', line):
                items.append(re.sub(r'^\d+\.\s*', '', line).strip())
        return items
    
    @staticmethod
    def _extract_summary_content(raw_output: str) -> str:
        """
        从原始输出中提取纯净的总结内容，过滤无关文本
        
        Args:
            raw_output: LLM 原始输出
            
        Returns:
            过滤后的纯净总结内容
        """
        # 首先处理重复内容 - 如果有多个 "## 会议整体摘要"，只保留第一个完整的总结
        if raw_output.count("## 会议整体摘要") >= 2:
            first_pos = raw_output.find("## 会议整体摘要")
            second_pos = raw_output.find("## 会议整体摘要", first_pos + 1)
            if second_pos > 0:
                raw_output = raw_output[:second_pos].strip()
        
        # 需要过滤的问候语模式（开头）
        start_filter_patterns = [
            r'^(好的|当然|以下是|这是|根据|让我|我来|我将|首先|接下来)[，,。.：:！!]?\s*',
            r'^(您好|你好|亲爱的|尊敬的)[，,。.：:！!]?\s*',
            r'^(总结|报告|会议记录)[：:]\s*',
        ]
        
        # 需要过滤的结尾模式
        end_filter_patterns = [
            r'^(希望|如果您|请随时|谢谢|感谢|祝您|以上)',
            r'^如果有',
            r'^请查收',
        ]
        
        lines = raw_output.strip().split('\n')
        filtered_lines = []
        in_content = False
        
        for line in lines:
            stripped = line.strip()
            
            # 检测是否进入正式内容区域
            if stripped.startswith('## '):
                in_content = True
            
            if in_content:
                # 检查是否是结尾无关内容
                should_filter_end = False
                for pattern in end_filter_patterns:
                    if re.match(pattern, stripped, re.IGNORECASE):
                        should_filter_end = True
                        break
                
                if not should_filter_end:
                    filtered_lines.append(line)
            else:
                # 检查是否是需要过滤的开头内容
                should_filter = False
                for pattern in start_filter_patterns:
                    if re.match(pattern, stripped, re.IGNORECASE):
                        should_filter = True
                        break
                
                if not should_filter and stripped:
                    # 如果不是过滤内容且非空，可能是正式内容开始
                    if stripped.startswith('## ') or stripped.startswith('- ') or stripped.startswith('* '):
                        in_content = True
                        filtered_lines.append(line)
        
        # 移除末尾空行
        while filtered_lines and not filtered_lines[-1].strip():
            filtered_lines.pop()
        
        return '\n'.join(filtered_lines).strip()
    
    @staticmethod
    def has_all_sections(summary: MeetingSummary) -> bool:
        """
        检查总结是否包含所有必需部分
        
        Args:
            summary: 会议总结对象
            
        Returns:
            是否包含所有部分
        """
        return bool(
            summary.overview and
            summary.key_decisions and
            summary.action_items and
            summary.risks_and_suggestions
        )
