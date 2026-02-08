"""
设计预设配置
从 PPT-Master 提取的专业设计规范
"""

from typing import Dict, Any


# ==================== 设计风格预设 ====================

DESIGN_PRESETS = {
    "consultant": {
        "name": "顶级咨询风格",
        "name_zh": "顶级咨询风格",
        "description": "专业、沉稳，适合商务报告、战略分析",
        "colors": {
            "primary": "#005587",      # 主色：深蓝
            "secondary": "#0076A8",    # 辅色：蓝
            "accent": "#F5A623",       # 强调：金橙
            "warning": "#E74C3C",      # 警示：红
            "success": "#27AE60",      # 成功：绿
            "background": "#FFFFFF",   # 背景：白
            "text_primary": "#2C3E50", # 主要文字
            "text_secondary": "#7F8C8D", # 次要文字
            "border": "#E0E0E0"        # 边框
        },
        "fonts": {
            "title_size": 48,
            "subtitle_size": 36,
            "body_size": 24,
            "caption_size": 18,
            "title_weight": "bold",
            "body_weight": "normal"
        },
        "layout": {
            "margin": 60,
            "padding": 32,
            "card_radius": 8,
            "spacing": 24
        }
    },
    
    "modern": {
        "name": "现代科技风格",
        "name_zh": "现代科技风格",
        "description": "现代、活力，适合科技产品、创新项目",
        "colors": {
            "primary": "#2196F3",      # 主色：亮蓝
            "secondary": "#42A5F5",    # 辅色：浅蓝
            "accent": "#FF9800",       # 强调：橙
            "warning": "#F44336",      # 警示：红
            "success": "#4CAF50",      # 成功：绿
            "background": "#FFFFFF",   # 背景：白
            "text_primary": "#212121", # 主要文字
            "text_secondary": "#757575", # 次要文字
            "border": "#E0E0E0"        # 边框
        },
        "fonts": {
            "title_size": 56,
            "subtitle_size": 40,
            "body_size": 20,
            "caption_size": 16,
            "title_weight": "bold",
            "body_weight": "normal"
        },
        "layout": {
            "margin": 50,
            "padding": 28,
            "card_radius": 12,
            "spacing": 20
        }
    },
    
    "academic": {
        "name": "学术风格",
        "name_zh": "学术风格",
        "description": "严谨、专业，适合学术报告、论文展示",
        "colors": {
            "primary": "#1A237E",      # 主色：深蓝
            "secondary": "#3F51B5",    # 辅色：靛蓝
            "accent": "#FF6F00",       # 强调：深橙
            "warning": "#D32F2F",      # 警示：红
            "success": "#388E3C",      # 成功：绿
            "background": "#FFFFFF",   # 背景：白
            "text_primary": "#263238", # 主要文字
            "text_secondary": "#78909C", # 次要文字
            "border": "#CFD8DC"        # 边框
        },
        "fonts": {
            "title_size": 44,
            "subtitle_size": 32,
            "body_size": 18,
            "caption_size": 14,
            "title_weight": "bold",
            "body_weight": "normal"
        },
        "layout": {
            "margin": 70,
            "padding": 24,
            "card_radius": 4,
            "spacing": 28
        }
    },
    
    "creative": {
        "name": "创意风格",
        "name_zh": "创意风格",
        "description": "活泼、创新，适合创意提案、品牌展示",
        "colors": {
            "primary": "#673AB7",      # 主色：紫
            "secondary": "#9C27B0",    # 辅色：深紫
            "accent": "#FFC107",       # 强调：琥珀
            "warning": "#E91E63",      # 警示：粉红
            "success": "#00BCD4",      # 成功：青
            "background": "#FAFAFA",   # 背景：浅灰
            "text_primary": "#212121", # 主要文字
            "text_secondary": "#9E9E9E", # 次要文字
            "border": "#E0E0E0"        # 边框
        },
        "fonts": {
            "title_size": 52,
            "subtitle_size": 38,
            "body_size": 22,
            "caption_size": 16,
            "title_weight": "bold",
            "body_weight": "normal"
        },
        "layout": {
            "margin": 55,
            "padding": 30,
            "card_radius": 16,
            "spacing": 22
        }
    },
    
    "minimal": {
        "name": "极简风格",
        "name_zh": "极简风格",
        "description": "简洁、清晰，适合产品介绍、用户指南",
        "colors": {
            "primary": "#000000",      # 主色：黑
            "secondary": "#424242",    # 辅色：深灰
            "accent": "#FF5722",       # 强调：红橙
            "warning": "#FF1744",      # 警示：亮红
            "success": "#00C853",      # 成功：亮绿
            "background": "#FFFFFF",   # 背景：纯白
            "text_primary": "#212121", # 主要文字
            "text_secondary": "#9E9E9E", # 次要文字
            "border": "#EEEEEE"        # 边框
        },
        "fonts": {
            "title_size": 48,
            "subtitle_size": 34,
            "body_size": 20,
            "caption_size": 15,
            "title_weight": "bold",
            "body_weight": "300"
        },
        "layout": {
            "margin": 80,
            "padding": 20,
            "card_radius": 0,
            "spacing": 32
        }
    }
}


# ==================== 内容密度配置 ====================

CONTENT_DENSITY_PRESETS = {
    "loose": {
        "name": "宽松（3-5要点/页）",
        "base_font_size": 24,
        "title_multiplier": 2.5,
        "subtitle_multiplier": 1.8,
        "body_multiplier": 1.0,
        "caption_multiplier": 0.75,
        "line_height": 1.6,
        "paragraph_spacing": 20
    },
    "normal": {
        "name": "正常（5-7要点/页）",
        "base_font_size": 20,
        "title_multiplier": 2.4,
        "subtitle_multiplier": 1.7,
        "body_multiplier": 1.0,
        "caption_multiplier": 0.8,
        "line_height": 1.5,
        "paragraph_spacing": 16
    },
    "dense": {
        "name": "密集（7+要点/页）",
        "base_font_size": 18,
        "title_multiplier": 2.2,
        "subtitle_multiplier": 1.6,
        "body_multiplier": 1.0,
        "caption_multiplier": 0.78,
        "line_height": 1.4,
        "paragraph_spacing": 12
    }
}


# ==================== 图表类型映射 ====================

CHART_TYPE_MAPPING = {
    # 对比类
    "对比": "bar_chart",
    "比较": "bar_chart",
    "排名": "horizontal_bar_chart",
    "vs": "grouped_bar_chart",
    
    # 趋势类
    "趋势": "line_chart",
    "增长": "area_chart",
    "变化": "line_chart",
    "时间": "timeline",
    
    # 占比类
    "占比": "pie_chart",
    "份额": "donut_chart",
    "构成": "stacked_bar_chart",
    "分布": "treemap_chart",
    
    # 指标类
    "指标": "kpi_cards",
    "KPI": "kpi_cards",
    "达成": "gauge_chart",
    "进度": "progress_bar_chart",
    
    # 流程类
    "流程": "process_flow",
    "步骤": "process_flow",
    "漏斗": "funnel_chart",
    "转化": "funnel_chart",
    
    # 关系类
    "组织": "org_chart",
    "架构": "org_chart",
    "流向": "sankey_chart",
    
    # 分析类
    "SWOT": "swot_analysis",
    "波特": "porter_five_forces",
    "矩阵": "matrix_2x2",
    "雷达": "radar_chart",
    "散点": "scatter_chart",
    
    # 项目管理
    "甘特": "gantt_chart",
    "排期": "gantt_chart",
    "项目": "gantt_chart"
}


# ==================== 辅助函数 ====================

def get_design_preset(style: str = "modern") -> Dict[str, Any]:
    """
    获取设计预设
    
    Args:
        style: 风格名称，可选值：consultant, modern, academic, creative, minimal
        
    Returns:
        设计预设字典
    """
    return DESIGN_PRESETS.get(style, DESIGN_PRESETS["modern"])


def get_content_density(density: str = "normal") -> Dict[str, Any]:
    """
    获取内容密度预设
    
    Args:
        density: 密度名称，可选值：loose, normal, dense
        
    Returns:
        密度预设字典
    """
    return CONTENT_DENSITY_PRESETS.get(density, CONTENT_DENSITY_PRESETS["normal"])


def detect_chart_type(content: str) -> str:
    """
    根据内容检测适合的图表类型
    
    Args:
        content: 文本内容
        
    Returns:
        图表文件名（不含扩展名）
    """
    content_lower = content.lower()
    
    # 按优先级匹配
    for keyword, chart_type in CHART_TYPE_MAPPING.items():
        if keyword.lower() in content_lower:
            return chart_type
    
    # 默认使用条形图
    return "bar_chart"


def get_available_charts() -> list:
    """获取所有可用的图表类型"""
    return list(set(CHART_TYPE_MAPPING.values()))


def get_available_styles() -> list:
    """获取所有可用的设计风格"""
    return [
        {
            "key": key,
            "name": preset["name"],
            "name_zh": preset["name_zh"],
            "description": preset["description"]
        }
        for key, preset in DESIGN_PRESETS.items()
    ]


# ==================== 导出 ====================

__all__ = [
    'DESIGN_PRESETS',
    'CONTENT_DENSITY_PRESETS',
    'CHART_TYPE_MAPPING',
    'get_design_preset',
    'get_content_density',
    'detect_chart_type',
    'get_available_charts',
    'get_available_styles'
]
