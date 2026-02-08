"""
PPT 质量检查服务
参考 PPT-Master 的 CRAP 设计原则和质量检查清单
"""

import logging
from typing import List, Dict, Any
from ..api.models import PPTOutline

logger = logging.getLogger(__name__)


class QualityChecker:
    """PPT 质量检查器"""
    
    def __init__(self):
        """初始化质量检查器"""
        self.min_font_size = 14  # 最小可读字号
        self.max_content_length = 500  # 单页最大内容长度
        self.recommended_slide_count = (8, 15)  # 推荐幻灯片数量范围
        self.max_bullet_points = 7  # 单页最大要点数
    
    def check_outline(self, outline: PPTOutline) -> List[Dict[str, Any]]:
        """
        检查大纲质量
        
        Args:
            outline: PPT 大纲
            
        Returns:
            问题列表
        """
        issues = []
        
        # 检查1：幻灯片数量
        slide_count = len(outline.slides)
        if slide_count < self.recommended_slide_count[0]:
            issues.append({
                "type": "warning",
                "category": "slide_count",
                "message": f"幻灯片数量较少（{slide_count}页），建议至少 {self.recommended_slide_count[0]} 页",
                "suggestion": "可以拆分复杂内容或添加案例说明"
            })
        elif slide_count > self.recommended_slide_count[1]:
            issues.append({
                "type": "info",
                "category": "slide_count",
                "message": f"幻灯片数量较多（{slide_count}页），可能超时",
                "suggestion": "如需演讲，建议控制在 15 页以内"
            })
        
        # 检查2：每页内容长度
        for i, slide in enumerate(outline.slides, 1):
            content = slide.get('content', '')
            content_length = len(content)
            
            if content_length > self.max_content_length:
                issues.append({
                    "type": "warning",
                    "category": "content_length",
                    "slide_number": i,
                    "message": f"第 {i} 页内容过多（{content_length}字），可能难以阅读",
                    "suggestion": "建议拆分为多页或提炼关键要点"
                })
            
            # 检查要点数量
            bullet_points = content.count('\n-') + content.count('\n•')
            if bullet_points > self.max_bullet_points:
                issues.append({
                    "type": "info",
                    "category": "bullet_points",
                    "slide_number": i,
                    "message": f"第 {i} 页要点过多（{bullet_points}个），信息密度高",
                    "suggestion": "建议减少到 5-7 个要点"
                })
        
        # 检查3：标题质量
        for i, slide in enumerate(outline.slides, 1):
            title = slide.get('title', '')
            if not title or len(title.strip()) == 0:
                issues.append({
                    "type": "error",
                    "category": "missing_title",
                    "slide_number": i,
                    "message": f"第 {i} 页缺少标题",
                    "suggestion": "每页都应有清晰的标题"
                })
            elif len(title) > 50:
                issues.append({
                    "type": "warning",
                    "category": "long_title",
                    "slide_number": i,
                    "message": f"第 {i} 页标题过长（{len(title)}字）",
                    "suggestion": "标题建议控制在 20 字以内"
                })
        
        # 检查4：缺少配图
        slides_with_images = sum(1 for slide in outline.slides if slide.get('images'))
        if slides_with_images == 0 and slide_count > 3:
            issues.append({
                "type": "info",
                "category": "no_images",
                "message": "PPT 缺少配图，可能显得单调",
                "suggestion": "建议为关键页面添加配图或图表"
            })
        
        # 检查5：重复标题
        titles = [slide.get('title', '').strip() for slide in outline.slides]
        duplicate_titles = [t for t in titles if titles.count(t) > 1 and t]
        if duplicate_titles:
            issues.append({
                "type": "warning",
                "category": "duplicate_titles",
                "message": f"存在重复标题：{', '.join(set(duplicate_titles))}",
                "suggestion": "建议使用更具体的标题以区分不同页面"
            })
        
        logger.info(f"Quality check completed: {len(issues)} issues found")
        return issues
    
    def check_crap_principles(self, outline: PPTOutline) -> List[Dict[str, Any]]:
        """
        检查 CRAP 设计原则
        C - Contrast (对比)
        R - Repetition (重复)
        A - Alignment (对齐)
        P - Proximity (亲密性)
        
        Args:
            outline: PPT 大纲
            
        Returns:
            建议列表
        """
        suggestions = []
        
        # C - Contrast（对比）
        suggestions.append({
            "principle": "Contrast",
            "principle_zh": "对比",
            "recommendation": "确保标题、正文、注释有明显的字号和颜色对比",
            "example": "标题 48px 粗体，正文 24px 常规，注释 18px 浅色"
        })
        
        # R - Repetition（重复）
        suggestions.append({
            "principle": "Repetition",
            "principle_zh": "重复",
            "recommendation": "保持相同类型元素的样式一致",
            "example": "所有要点使用相同符号、所有卡片使用相同圆角和阴影"
        })
        
        # A - Alignment（对齐）
        suggestions.append({
            "principle": "Alignment",
            "principle_zh": "对齐",
            "recommendation": "所有元素都应沿网格线对齐",
            "example": "标题左对齐、内容统一缩进、图片与文字顶部对齐"
        })
        
        # P - Proximity（亲密性）
        suggestions.append({
            "principle": "Proximity",
            "principle_zh": "亲密性",
            "recommendation": "相关元素靠近，不相关元素分离",
            "example": "标题与内容间距小、不同部分间距大"
        })
        
        return suggestions
    
    def generate_report(self, outline: PPTOutline) -> Dict[str, Any]:
        """
        生成完整的质量检查报告
        
        Args:
            outline: PPT 大纲
            
        Returns:
            检查报告
        """
        issues = self.check_outline(outline)
        crap_suggestions = self.check_crap_principles(outline)
        
        # 分类问题
        errors = [i for i in issues if i['type'] == 'error']
        warnings = [i for i in issues if i['type'] == 'warning']
        infos = [i for i in issues if i['type'] == 'info']
        
        # 计算质量分数
        total_checks = 10
        deductions = len(errors) * 2 + len(warnings) * 1 + len(infos) * 0.5
        quality_score = max(0, min(100, 100 - deductions * 5))
        
        # 质量评级
        if quality_score >= 90:
            quality_grade = "优秀"
        elif quality_score >= 75:
            quality_grade = "良好"
        elif quality_score >= 60:
            quality_grade = "合格"
        else:
            quality_grade = "需改进"
        
        return {
            "quality_score": round(quality_score, 1),
            "quality_grade": quality_grade,
            "summary": {
                "total_issues": len(issues),
                "errors": len(errors),
                "warnings": len(warnings),
                "infos": len(infos)
            },
            "issues": issues,
            "crap_suggestions": crap_suggestions,
            "overall_assessment": self._get_overall_assessment(quality_score, errors, warnings)
        }
    
    def _get_overall_assessment(self, score: float, errors: List, warnings: List) -> str:
        """生成总体评估"""
        if score >= 90:
            return "PPT 结构合理，质量优秀！可以直接使用。"
        elif score >= 75:
            if errors:
                return "PPT 整体良好，但存在一些问题需要修复。"
            else:
                return "PPT 质量良好，建议根据警告优化细节。"
        elif score >= 60:
            return "PPT 基本可用，建议修复错误并优化部分内容。"
        else:
            return "PPT 存在较多问题，强烈建议修改后再使用。"


# 全局单例
_quality_checker = None

def get_quality_checker() -> QualityChecker:
    """获取质量检查器单例"""
    global _quality_checker
    if _quality_checker is None:
        _quality_checker = QualityChecker()
    return _quality_checker
