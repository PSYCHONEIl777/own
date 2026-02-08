"""
设计增强 API
提供设计风格、图表生成、质量检查等功能
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from ..services.chart_service import get_chart_generator
from ..services.quality_checker import get_quality_checker
from ..config.design_presets import get_available_styles, get_design_preset, CONTENT_DENSITY_PRESETS
from ..api.models import PPTOutline

router = APIRouter(prefix="/api/design", tags=["Design Enhancement"])


# ==================== 请求模型 ====================

class ChartDetectionRequest(BaseModel):
    """图表检测请求"""
    content: str


class QualityCheckRequest(BaseModel):
    """质量检查请求"""
    outline: Dict[str, Any]


# ==================== API 端点 ====================

@router.get("/styles")
async def get_design_styles():
    """
    获取所有可用的设计风格
    
    Returns:
        设计风格列表
    """
    try:
        styles = get_available_styles()
        return {
            "success": True,
            "count": len(styles),
            "styles": styles
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/styles/{style_key}")
async def get_style_detail(style_key: str):
    """
    获取指定设计风格的详细信息
    
    Args:
        style_key: 风格键名
        
    Returns:
        设计风格详情
    """
    try:
        preset = get_design_preset(style_key)
        if not preset:
            raise HTTPException(status_code=404, detail=f"Style '{style_key}' not found")
        
        return {
            "success": True,
            "style_key": style_key,
            "style": preset
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/content-densities")
async def get_content_densities():
    """
    获取所有内容密度预设
    
    Returns:
        内容密度列表
    """
    try:
        densities = [
            {
                "key": key,
                "name": preset["name"],
                "base_font_size": preset["base_font_size"],
                "line_height": preset["line_height"]
            }
            for key, preset in CONTENT_DENSITY_PRESETS.items()
        ]
        
        return {
            "success": True,
            "count": len(densities),
            "densities": densities
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/charts")
async def get_available_charts():
    """
    获取所有可用的图表类型
    
    Returns:
        图表类型列表
    """
    try:
        chart_gen = get_chart_generator()
        charts = chart_gen.get_available_charts()
        
        # 添加描述
        chart_list = [
            {
                "type": chart,
                "description": chart_gen.get_chart_description(chart)
            }
            for chart in charts
        ]
        
        return {
            "success": True,
            "count": len(chart_list),
            "charts": chart_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/charts/detect")
async def detect_chart_type(request: ChartDetectionRequest):
    """
    检测内容适合的图表类型
    
    Args:
        request: 包含内容的请求
        
    Returns:
        推荐的图表类型
    """
    try:
        chart_gen = get_chart_generator()
        suggestions = chart_gen.suggest_charts_for_content(request.content)
        
        return {
            "success": True,
            "content_preview": request.content[:100] + "..." if len(request.content) > 100 else request.content,
            "suggestions": suggestions
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/quality-check")
async def check_quality(request: QualityCheckRequest):
    """
    检查 PPT 大纲质量
    
    Args:
        request: 包含大纲的请求
        
    Returns:
        质量检查报告
    """
    try:
        # 转换为 PPTOutline 对象
        outline_data = request.outline
        outline = PPTOutline(
            title=outline_data.get('title', ''),
            slides=outline_data.get('slides', []),
            metadata=outline_data.get('metadata', {})
        )
        
        checker = get_quality_checker()
        report = checker.generate_report(outline)
        
        return {
            "success": True,
            "report": report
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_design_stats():
    """
    获取设计资源统计信息
    
    Returns:
        统计信息
    """
    try:
        chart_gen = get_chart_generator()
        
        return {
            "success": True,
            "stats": {
                "design_styles": len(get_available_styles()),
                "chart_templates": chart_gen.count_templates(),
                "content_densities": len(CONTENT_DENSITY_PRESETS),
                "status": "ready"
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
