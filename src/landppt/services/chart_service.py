"""
图表生成服务
支持三种模式：AI 动态生成、模板参考、混合模式
避免被模板局限，保持灵活性
"""

import os
import re
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from xml.etree import ElementTree as ET

from ..config.design_presets import detect_chart_type, CHART_TYPE_MAPPING

logger = logging.getLogger(__name__)


class ChartGenerationMode:
    """图表生成模式"""
    AI_GENERATE = "ai_generate"        # AI 完全动态生成（不受模板限制）
    TEMPLATE_ONLY = "template_only"    # 仅使用模板（快速但受限）
    HYBRID = "hybrid"                  # 混合模式：AI 参考模板风格生成（推荐）


class ChartGenerator:
    """图表生成器 - 支持多种生成模式"""
    
    def __init__(self, templates_dir: str = None, mode: str = ChartGenerationMode.HYBRID):
        """
        初始化图表生成器
        
        Args:
            templates_dir: 模板目录路径
            mode: 生成模式（ai_generate/template_only/hybrid）
        """
        if templates_dir is None:
            # 默认使用项目根目录下的 templates
            project_root = Path(__file__).parent.parent.parent.parent
            templates_dir = project_root / "templates" / "charts"
        
        self.templates_dir = Path(templates_dir)
        self.mode = mode
        
        if not self.templates_dir.exists():
            logger.warning(f"Chart templates directory not found: {self.templates_dir}")
            logger.info("Will use AI generation mode by default")
            self.mode = ChartGenerationMode.AI_GENERATE
        else:
            logger.info(f"Chart generator initialized with {self.count_templates()} templates, mode: {self.mode}")
    
    def count_templates(self) -> int:
        """统计可用模板数量"""
        if not self.templates_dir.exists():
            return 0
        return len(list(self.templates_dir.glob("*.svg")))
    
    def get_available_charts(self) -> List[str]:
        """获取所有可用的图表类型"""
        if not self.templates_dir.exists():
            return []
        
        charts = []
        for svg_file in self.templates_dir.glob("*.svg"):
            chart_name = svg_file.stem
            charts.append(chart_name)
        
        return sorted(charts)
    
    def detect_chart_need(self, content: str) -> Optional[str]:
        """
        检测内容是否需要图表
        
        Args:
            content: 幻灯片内容
            
        Returns:
            图表类型名称，如果不需要图表则返回 None
        """
        # 检测是否包含数据关键词
        data_keywords = [
            "数据", "统计", "对比", "趋势", "增长", "占比", "份额",
            "指标", "KPI", "进度", "完成", "流程", "步骤",
            "vs", "对比", "排名", "分析", "SWOT", "矩阵"
        ]
        
        content_lower = content.lower()
        
        for keyword in data_keywords:
            if keyword.lower() in content_lower:
                chart_type = detect_chart_type(content)
                logger.info(f"Detected chart need: {chart_type} (keyword: {keyword})")
                return chart_type
        
        return None
    
    def load_template(self, chart_type: str) -> Optional[str]:
        """
        加载图表模板
        
        Args:
            chart_type: 图表类型
            
        Returns:
            SVG 模板内容
        """
        template_path = self.templates_dir / f"{chart_type}.svg"
        
        if not template_path.exists():
            logger.warning(f"Chart template not found: {template_path}")
            return None
        
        try:
            with open(template_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Failed to load chart template: {e}")
            return None
    
    def extract_chart_structure(self, svg_content: str) -> Dict[str, Any]:
        """
        提取图表结构信息
        
        Args:
            svg_content: SVG 内容
            
        Returns:
            图表结构信息
        """
        try:
            # 简单提取一些基本信息
            width_match = re.search(r'width="(\d+)"', svg_content)
            height_match = re.search(r'height="(\d+)"', svg_content)
            
            return {
                "width": int(width_match.group(1)) if width_match else 1280,
                "height": int(height_match.group(1)) if height_match else 720,
                "has_title": "<text" in svg_content,
                "has_legend": "legend" in svg_content.lower(),
                "element_count": svg_content.count("<rect") + svg_content.count("<circle")
            }
        except Exception as e:
            logger.error(f"Failed to extract chart structure: {e}")
            return {}
    
    def generate_chart_placeholder(self, chart_type: str, width: int = 800, height: int = 450) -> str:
        """
        生成图表占位符
        
        Args:
            chart_type: 图表类型
            width: 宽度
            height: 高度
            
        Returns:
            SVG 占位符
        """
        return f'''<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">
  <rect width="{width}" height="{height}" fill="#F5F5F5" rx="8"/>
  <rect x="20" y="20" width="{width-40}" height="{height-40}" fill="white" stroke="#E0E0E0" stroke-width="2" rx="4"/>
  <text x="{width/2}" y="{height/2-20}" text-anchor="middle" font-size="24" fill="#666" font-family="Arial, sans-serif">
    📊 {chart_type.replace('_', ' ').title()}
  </text>
  <text x="{width/2}" y="{height/2+20}" text-anchor="middle" font-size="16" fill="#999" font-family="Arial, sans-serif">
    (图表占位符 - 可手动替换)
  </text>
</svg>'''
    
    def get_chart_description(self, chart_type: str) -> str:
        """
        获取图表描述
        
        Args:
            chart_type: 图表类型
            
        Returns:
            图表描述
        """
        descriptions = {
            "bar_chart": "柱状图 - 适合类别数据对比",
            "line_chart": "折线图 - 适合趋势变化展示",
            "pie_chart": "饼图 - 适合占比构成分析",
            "donut_chart": "环形图 - 适合占比展示（带中心数据）",
            "area_chart": "面积图 - 适合趋势累积展示",
            "scatter_chart": "散点图 - 适合相关性分析",
            "radar_chart": "雷达图 - 适合多维度评估",
            "funnel_chart": "漏斗图 - 适合转化流程分析",
            "gantt_chart": "甘特图 - 适合项目进度管理",
            "kpi_cards": "KPI 卡片 - 适合关键指标展示",
            "gauge_chart": "仪表盘 - 适合目标达成度",
            "progress_bar_chart": "进度条 - 适合多项目标对比",
            "swot_analysis": "SWOT 分析 - 适合战略分析",
            "porter_five_forces": "波特五力 - 适合行业竞争分析",
            "matrix_2x2": "四象限矩阵 - 适合分类分析",
            "sankey_chart": "桑基图 - 适合流向可视化",
            "treemap_chart": "树状图 - 适合层级占比",
            "org_chart": "组织架构图 - 适合层级关系",
            "process_flow": "流程图 - 适合业务流程",
            "timeline": "时间轴 - 适合时序事件",
            "heatmap_chart": "热力图 - 适合矩阵数据",
            "waterfall_chart": "瀑布图 - 适合增减变化",
            "bubble_chart": "气泡图 - 适合三维数据",
            "box_plot_chart": "箱线图 - 适合统计分析",
            "pareto_chart": "帕累托图 - 适合80/20分析"
        }
        
        return descriptions.get(chart_type, f"{chart_type} - 专业图表")
    
    def suggest_charts_for_content(self, content: str) -> List[Dict[str, str]]:
        """
        为内容推荐合适的图表
        
        Args:
            content: 内容文本
            
        Returns:
            推荐的图表列表
        """
        suggestions = []
        
        # 检测可能的图表类型
        detected_type = self.detect_chart_need(content)
        
        if detected_type:
            suggestions.append({
                "type": detected_type,
                "description": self.get_chart_description(detected_type),
                "confidence": "high"
            })
        
        # 添加通用推荐
        if "对比" in content or "vs" in content.lower():
            suggestions.append({
                "type": "bar_chart",
                "description": self.get_chart_description("bar_chart"),
                "confidence": "medium"
            })
        
        if "趋势" in content or "增长" in content:
            suggestions.append({
                "type": "line_chart",
                "description": self.get_chart_description("line_chart"),
                "confidence": "medium"
            })
        
        # 去重
        seen = set()
        unique_suggestions = []
        for s in suggestions:
            if s["type"] not in seen:
                seen.add(s["type"])
                unique_suggestions.append(s)
        
        return unique_suggestions
    
    async def generate_chart_with_ai(
        self,
        chart_type: str,
        data: Dict[str, Any],
        style_preset: Optional[Dict] = None
    ) -> str:
        """
        使用 AI 动态生成图表
        **不受模板限制，完全自定义**
        
        Args:
            chart_type: 图表类型
            data: 图表数据
            style_preset: 设计风格预设
            
        Returns:
            生成的 SVG 代码
            
        Note:
            这个方法让你可以生成任何自定义图表，
            不受 33 个模板的限制！
        """
        logger.info(f"Generating chart with AI: {chart_type}")
        
        # 构建 AI prompt
        prompt = f"""请生成一个专业的 {chart_type} SVG 图表。

数据：{data}

要求：
1. 生成标准 SVG 格式
2. viewBox="0 0 800 450"
3. 使用现代配色方案
4. 包含标题、图例、数据标签
5. 美观专业，适合商务演示

请直接返回完整的 SVG 代码，不要额外说明。
"""
        
        # 这里需要集成你的 AI 服务
        # 示例：调用 OpenAI/Claude 生成
        try:
            # TODO: 集成 AI provider
            # svg_code = await self.ai_service.generate(prompt)
            
            # 暂时返回一个说明性占位符
            return self.generate_ai_placeholder(chart_type, data)
            
        except Exception as e:
            logger.error(f"AI chart generation failed: {e}")
            # Fallback 到模板或占位符
            template = self.load_template(chart_type)
            if template:
                return template
            else:
                return self.generate_chart_placeholder(chart_type)
    
    def generate_ai_placeholder(self, chart_type: str, data: Dict[str, Any]) -> str:
        """
        生成AI图表占位符（待实现AI集成）
        """
        return f'''<svg width="800" height="450" viewBox="0 0 800 450" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="aiGradient" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#667eea"/>
      <stop offset="100%" stop-color="#764ba2"/>
    </linearGradient>
  </defs>
  
  <rect width="800" height="450" fill="url(#aiGradient)" opacity="0.1" rx="12"/>
  <rect x="30" y="30" width="740" height="390" fill="white" stroke="#E0E0E0" stroke-width="2" rx="8"/>
  
  <text x="400" y="200" text-anchor="middle" font-size="28" fill="#667eea" font-family="Arial, sans-serif" font-weight="bold">
    🤖 AI 动态图表生成
  </text>
  
  <text x="400" y="240" text-anchor="middle" font-size="18" fill="#666" font-family="Arial, sans-serif">
    {chart_type.replace('_', ' ').title()}
  </text>
  
  <text x="400" y="280" text-anchor="middle" font-size="14" fill="#999" font-family="Arial, sans-serif">
 不受模板限制 · 完全自定义 · 智能生成
  </text>
  
  <text x="400" y="320" text-anchor="middle" font-size="12" fill="#AAA" font-family="Courier" font-family="Arial, sans-serif">
    数据: {len(data)} 项
  </text>
</svg>'''
    
    def get_generation_strategy(self, content: str) -> Dict[str, Any]:
        """
        根据内容推荐图表生成策略
        
        Returns:
            推荐策略
        """
        chart_type = self.detect_chart_need(content)
        
        return {
            "chart_type": chart_type,
            "strategies": [
                {
                    "mode": "ai_generate",
                    "name": "AI 动态生成",
                    "pros": ["完全自定义", "不受限制", "智能适配"],
                    "cons": ["需要 AI 调用", "稍慢"],
                    "recommended": not self.templates_dir.exists()
                },
                {
                    "mode": "template_only",
                    "name": "使用模板",
                    "pros": ["快速", "稳定", "美观"],
                    "cons": ["仅 33 种图表", "不能自定义"],
                    "recommended": chart_type and self.load_template(chart_type) is not None
                },
                {
                    "mode": "hybrid",
                    "name": "混合模式（推荐）",
                    "pros": ["参考模板风格", "AI 生成自定义内容", "最佳平衡"],
                    "cons": ["稍复杂"],
                    "recommended": True
                }
            ]
        }
    
    def auto_select_strategy(self, content: str, data: Optional[Dict] = None) -> str:
        """
        智能自动选择最优策略
        
        Args:
            content: 内容文本
            data: 数据（如果有）
            
        Returns:
            推荐的策略模式
            
        策略选择逻辑：
        1. 如果有明确数据 + 对应模板 → 使用模板（快速）
        2. 如果内容复杂 / 无对应模板 → AI 生成（灵活）
        3. 默认 → 混合模式（平衡）
        """
        chart_type = self.detect_chart_need(content)
        
        # 情况1：检测到图表类型 且 有对应模板
        if chart_type and self.load_template(chart_type) is not None:
            # 如果提供了数据，用混合模式（AI填充数据）
            if data:
                return ChartGenerationMode.HYBRID
            # 否则直接用模板（最快）
            else:
                return ChartGenerationMode.TEMPLATE_ONLY
        
        # 情况2：没有检测到图表 或 无对应模板
        elif chart_type is None or self.load_template(chart_type) is None:
            # 用 AI 生成（完全自定义）
            return ChartGenerationMode.AI_GENERATE
        
        # 情况3：默认混合模式
        else:
            return ChartGenerationMode.HYBRID
    
    async def generate_chart_auto(
        self,
        content: str,
        data: Optional[Dict] = None,
        style_preset: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        自动选择策略并生成图表
        **推荐使用这个方法，无需手动选择策略**
        
        Args:
            content: 内容文本
            data: 图表数据（可选）
            style_preset: 设计风格（可选）
            
        Returns:
            图表生成结果，包含 SVG 和元数据
        """
        # 自动选择策略
        strategy = self.auto_select_strategy(content, data)
        chart_type = self.detect_chart_need(content)
        
        logger.info(f"Auto-selected strategy: {strategy} for chart type: {chart_type}")
        
        # 根据策略生成
        if strategy == ChartGenerationMode.TEMPLATE_ONLY:
            svg_content = self.load_template(chart_type or "bar_chart")
            method = "template"
            
        elif strategy == ChartGenerationMode.AI_GENERATE:
            svg_content = await self.generate_chart_with_ai(
                chart_type or "custom_chart",
                data or {},
                style_preset
            )
            method = "ai_generate"
            
        else:  # HYBRID
            # 混合模式：参考模板，AI 填充数据
            template = self.load_template(chart_type or "bar_chart")
            if template and data:
                # TODO: 实现混合生成（AI 根据模板风格填充数据）
                svg_content = template  # 暂时用模板
                method = "hybrid_template_fallback"
            else:
                svg_content = await self.generate_chart_with_ai(
                    chart_type or "custom_chart",
                    data or {},
                    style_preset
                )
                method = "hybrid_ai_fallback"
        
        return {
            "svg": svg_content,
            "chart_type": chart_type,
            "strategy": strategy,
            "method": method,
            "data_provided": data is not None
        }


# 全局单例
_chart_generator = None

def get_chart_generator() -> ChartGenerator:
    """获取图表生成器单例"""
    global _chart_generator
    if _chart_generator is None:
        _chart_generator = ChartGenerator()
    return _chart_generator
