"""文件导出服务"""
import os
import platform
from typing import Optional
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from src.data.models import TranscriptSegment


class ExportService:
    """文件导出服务，支持 TXT, Markdown, DOCX, PDF 格式"""
    
    # 中文字体是否已注册
    _chinese_font_registered = False
    _chinese_font_name: Optional[str] = None
    
    def __init__(self):
        """初始化导出服务，配置中文字体支持"""
        self._register_chinese_fonts()
    
    def _get_chinese_font_path(self) -> Optional[str]:
        """
        获取系统中文字体路径
        
        Returns:
            中文字体文件路径，如果未找到返回 None
        """
        system = platform.system()
        
        # Windows 字体路径
        if system == 'Windows':
            font_paths = [
                'C:/Windows/Fonts/msyh.ttc',      # 微软雅黑
                'C:/Windows/Fonts/simsun.ttc',    # 宋体
                'C:/Windows/Fonts/simhei.ttf',    # 黑体
                'C:/Windows/Fonts/simkai.ttf',    # 楷体
            ]
        # macOS 字体路径
        elif system == 'Darwin':
            font_paths = [
                '/System/Library/Fonts/PingFang.ttc',
                '/System/Library/Fonts/STHeiti Light.ttc',
                '/Library/Fonts/Arial Unicode.ttf',
            ]
        # Linux 字体路径
        else:
            font_paths = [
                '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
                '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
                '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            ]
        
        for font_path in font_paths:
            if os.path.exists(font_path):
                return font_path
        
        return None
    
    def _register_chinese_fonts(self) -> None:
        """注册中文字体用于 PDF 导出"""
        if ExportService._chinese_font_registered:
            return
        
        font_path = self._get_chinese_font_path()
        if font_path:
            try:
                pdfmetrics.registerFont(TTFont('ChineseFont', font_path))
                ExportService._chinese_font_name = 'ChineseFont'
                ExportService._chinese_font_registered = True
            except Exception:
                # 字体注册失败，使用默认字体
                pass
    
    def export_txt(self, content: str, path: str) -> bool:
        """
        导出为 TXT 文件
        
        Args:
            content: 要导出的内容
            path: 保存路径
            
        Returns:
            导出是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except IOError:
            return False
    
    def export_markdown(self, content: str, path: str) -> bool:
        """
        导出为 Markdown 文件
        
        Args:
            content: 要导出的内容
            path: 保存路径
            
        Returns:
            导出是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except IOError:
            return False
    
    def export_docx(self, content: str, path: str) -> bool:
        """
        导出为 DOCX 文件（使用中文字体）
        
        Args:
            content: 要导出的内容
            path: 保存路径
            
        Returns:
            导出是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
            doc = Document()
            
            # 设置默认字体为中文字体
            doc.styles['Normal'].font.name = '微软雅黑'
            doc.styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            
            # 按段落添加内容
            for paragraph in content.split('\n'):
                if paragraph.strip():
                    p = doc.add_paragraph(paragraph)
                    # 设置段落字体
                    for run in p.runs:
                        run.font.name = '微软雅黑'
                        run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
                        run.font.size = Pt(12)
            
            doc.save(path)
            return True
        except Exception:
            return False
    
    def export_pdf(self, content: str, path: str) -> bool:
        """
        导出为 PDF 文件（嵌入中文字体）
        
        Args:
            content: 要导出的内容
            path: 保存路径
            
        Returns:
            导出是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
            
            doc = SimpleDocTemplate(path, pagesize=A4)
            styles = getSampleStyleSheet()
            
            # 使用中文字体（如果已注册）
            font_name = ExportService._chinese_font_name or 'Helvetica'
            
            # 创建支持中文的样式
            style = ParagraphStyle(
                'Chinese',
                parent=styles['Normal'],
                fontName=font_name,
                fontSize=12,
                leading=18
            )
            
            story = []
            for paragraph in content.split('\n'):
                if paragraph.strip():
                    # 转义特殊字符
                    safe_text = paragraph.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    story.append(Paragraph(safe_text, style))
                    story.append(Spacer(1, 6))
            
            if story:
                doc.build(story)
            else:
                # 空内容时创建空 PDF
                doc.build([Paragraph(" ", style)])
            
            return True
        except Exception:
            return False
    
    def export_segments_txt(
        self, 
        segments: list[TranscriptSegment], 
        path: str,
        show_timestamps: bool = True, 
        show_speakers: bool = True
    ) -> bool:
        """
        导出带时间戳和说话人的转录片段为 TXT
        
        Args:
            segments: 转录片段列表
            path: 保存路径
            show_timestamps: 是否显示时间戳
            show_speakers: 是否显示说话人
            
        Returns:
            导出是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
            
            lines = []
            for seg in segments:
                lines.append(seg.format_display(show_timestamps, show_speakers))
            
            with open(path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))
            return True
        except IOError:
            return False
    
    def export_segments_docx(
        self, 
        segments: list[TranscriptSegment], 
        path: str,
        show_timestamps: bool = True, 
        show_speakers: bool = True
    ) -> bool:
        """
        导出带时间戳和说话人的转录片段为 DOCX
        
        Args:
            segments: 转录片段列表
            path: 保存路径
            show_timestamps: 是否显示时间戳
            show_speakers: 是否显示说话人
            
        Returns:
            导出是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
            doc = Document()
            
            # 设置默认字体为中文字体
            doc.styles['Normal'].font.name = '微软雅黑'
            doc.styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            
            for seg in segments:
                text = seg.format_display(show_timestamps, show_speakers)
                p = doc.add_paragraph(text)
                for run in p.runs:
                    run.font.name = '微软雅黑'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
                    run.font.size = Pt(12)
            
            doc.save(path)
            return True
        except Exception:
            return False
    
    def export_segments_pdf(
        self, 
        segments: list[TranscriptSegment], 
        path: str,
        show_timestamps: bool = True, 
        show_speakers: bool = True
    ) -> bool:
        """
        导出带时间戳和说话人的转录片段为 PDF
        
        Args:
            segments: 转录片段列表
            path: 保存路径
            show_timestamps: 是否显示时间戳
            show_speakers: 是否显示说话人
            
        Returns:
            导出是否成功
        """
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
            
            doc = SimpleDocTemplate(path, pagesize=A4)
            styles = getSampleStyleSheet()
            
            font_name = ExportService._chinese_font_name or 'Helvetica'
            
            style = ParagraphStyle(
                'Chinese',
                parent=styles['Normal'],
                fontName=font_name,
                fontSize=12,
                leading=18
            )
            
            story = []
            for seg in segments:
                text = seg.format_display(show_timestamps, show_speakers)
                safe_text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                story.append(Paragraph(safe_text, style))
                story.append(Spacer(1, 6))
            
            if story:
                doc.build(story)
            else:
                doc.build([Paragraph(" ", style)])
            
            return True
        except Exception:
            return False
