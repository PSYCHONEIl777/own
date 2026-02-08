"""
缓存管理 API 路由
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional
import logging

from ...services.cache_manager import get_cache_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/cache", tags=["cache"])


@router.get("/stats")
async def get_cache_stats():
    """获取缓存统计信息"""
    try:
        cache_manager = get_cache_manager()
        stats = cache_manager.get_stats()
        
        # 添加总缓存大小
        stats['total_size_mb'] = cache_manager.get_size_mb()
        
        return JSONResponse(content=stats)
    
    except Exception as e:
        logger.error(f"获取缓存统计失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/clear")
async def clear_cache(category: Optional[str] = None):
    """
    清空缓存
    
    Args:
        category: 可选，指定要清空的缓存分类 (research, outlines, style_genes)
                 如果不指定则清空所有缓存
    """
    try:
        cache_manager = get_cache_manager()
        
        # 记录清空前的大小
        before_size = cache_manager.get_size_mb()
        
        # 清空缓存
        cache_manager.clear(category)
        
        # 记录清空后的大小
        after_size = cache_manager.get_size_mb()
        freed_mb = before_size - after_size
        
        message = f"已清空 {category if category else '所有'} 缓存"
        logger.info(f"{message}，释放 {freed_mb:.2f} MB 空间")
        
        return JSONResponse(content={
            "success": True,
            "message": message,
            "freed_mb": round(freed_mb, 2),
            "remaining_size_mb": round(after_size, 2)
        })
    
    except Exception as e:
        logger.error(f"清空缓存失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{category}/{key}")
async def delete_cache_item(category: str, key: str):
    """
    删除指定的缓存项
    
    Args:
        category: 缓存分类
        key: 缓存键
    """
    try:
        cache_manager = get_cache_manager()
        cache_manager.delete(key, category)
        
        return JSONResponse(content={
            "success": True,
            "message": f"已删除缓存项: {category}/{key}"
        })
    
    except Exception as e:
        logger.error(f"删除缓存项失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))
