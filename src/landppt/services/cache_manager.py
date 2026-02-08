"""
缓存管理模块
提供基于文件的缓存机制，支持 TTL 过期策略
"""

import json
import hashlib
import time
import os
import shutil
from typing import Optional, Dict, Any, List
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class CacheManager:
    """文件缓存管理器"""
    
    def __init__(self, cache_dir: str = "/tmp/landppt_cache", config: Optional[Dict[str, Any]] = None):
        """
        初始化缓存管理器
        
        Args:
            cache_dir: 缓存根目录
            config: 缓存配置
        """
        self.cache_dir = Path(cache_dir)
        self.config = config or self._default_config()
        
        # 创建缓存目录
        self._init_cache_dirs()
        
        # 缓存统计
        self.stats = {
            'hits': 0,
            'misses': 0,
            'sets': 0,
            'deletes': 0
        }
    
    def _default_config(self) -> Dict[str, Any]:
        """默认配置"""
        return {
            'enabled': True,
            'ttl': {
                'research': 86400,      # 24 hours
                'outlines': 3600,       # 1 hour
                'style_genes': 604800   # 7 days
            },
            'max_size_mb': 1000,
            'auto_cleanup': True
        }
    
    def _init_cache_dirs(self):
        """初始化缓存目录结构"""
        categories = ['research', 'outlines', 'style_genes']
        for category in categories:
            category_dir = self.cache_dir / category
            category_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"缓存目录初始化完成: {self.cache_dir}")
    
    def _make_cache_key(self, key: str) -> str:
        """
        生成缓存键的哈希值
        
        Args:
            key: 原始键
            
        Returns:
            MD5 哈希值
        """
        return hashlib.md5(key.encode('utf-8')).hexdigest()
    
    def _get_cache_path(self, key: str, category: str) -> Path:
        """
        获取缓存文件路径
        
        Args:
            key: 缓存键
            category: 缓存分类
            
        Returns:
            缓存文件路径
        """
        hashed_key = self._make_cache_key(key)
        return self.cache_dir / category / f"{hashed_key}.json"
    
    def _is_expired(self, cache_path: Path, ttl: int) -> bool:
        """
        检查缓存是否过期
        
        Args:
            cache_path: 缓存文件路径
            ttl: 过期时间（秒）
            
        Returns:
            是否过期
        """
        if not cache_path.exists():
            return True
        
        file_mtime = cache_path.stat().st_mtime
        current_time = time.time()
        age = current_time - file_mtime
        
        return age > ttl
    
    def get(self, key: str, category: str) -> Optional[Any]:
        """
        获取缓存
        
        Args:
            key: 缓存键
            category: 缓存分类（research, outlines, style_genes）
            
        Returns:
            缓存的数据，如果不存在或过期则返回 None
        """
        if not self.config['enabled']:
            return None
        
        cache_path = self._get_cache_path(key, category)
        ttl = self.config['ttl'].get(category, 3600)
        
        # 检查文件是否存在且未过期
        if not cache_path.exists() or self._is_expired(cache_path, ttl):
            self.stats['misses'] += 1
            if cache_path.exists():
                logger.debug(f"缓存过期: {category}/{key[:20]}...")
                cache_path.unlink()  # 删除过期文件
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.stats['hits'] += 1
            logger.info(f"✅ 缓存命中: {category}/{key[:20]}... (节省 token)")
            return data
        
        except Exception as e:
            logger.error(f"读取缓存失败: {e}")
            self.stats['misses'] += 1
            return None
    
    def set(self, key: str, value: Any, category: str, ttl: Optional[int] = None):
        """
        设置缓存
        
        Args:
            key: 缓存键
            value: 要缓存的数据
            category: 缓存分类
            ttl: 自定义过期时间（秒），如果不指定则使用配置的默认值
        """
        if not self.config['enabled']:
            return
        
        cache_path = self._get_cache_path(key, category)
        
        try:
            # 确保目录存在
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 写入缓存
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(value, f, ensure_ascii=False, indent=2)
            
            self.stats['sets'] += 1
            logger.info(f"💾 缓存已保存: {category}/{key[:20]}... (TTL: {ttl or self.config['ttl'].get(category)}s)")
            
            # 自动清理
            if self.config['auto_cleanup']:
                self._cleanup_category(category)
        
        except Exception as e:
            logger.error(f"保存缓存失败: {e}")
    
    def delete(self, key: str, category: str):
        """
        删除缓存
        
        Args:
            key: 缓存键
            category: 缓存分类
        """
        cache_path = self._get_cache_path(key, category)
        
        if cache_path.exists():
            cache_path.unlink()
            self.stats['deletes'] += 1
            logger.info(f"🗑️ 缓存已删除: {category}/{key[:20]}...")
    
    def clear(self, category: Optional[str] = None):
        """
        清空缓存
        
        Args:
            category: 指定分类，如果为 None 则清空所有缓存
        """
        if category:
            category_dir = self.cache_dir / category
            if category_dir.exists():
                shutil.rmtree(category_dir)
                category_dir.mkdir(parents=True, exist_ok=True)
                logger.info(f"🗑️ 已清空 {category} 缓存")
        else:
            if self.cache_dir.exists():
                shutil.rmtree(self.cache_dir)
                self._init_cache_dirs()
                logger.info("🗑️ 已清空所有缓存")
    
    def _cleanup_category(self, category: str):
        """
        清理分类下的过期文件
        
        Args:
            category: 缓存分类
        """
        category_dir = self.cache_dir / category
        if not category_dir.exists():
            return
        
        ttl = self.config['ttl'].get(category, 3600)
        expired_count = 0
        
        for cache_file in category_dir.glob('*.json'):
            if self._is_expired(cache_file, ttl):
                cache_file.unlink()
                expired_count += 1
        
        if expired_count > 0:
            logger.debug(f"清理了 {expired_count} 个过期的 {category} 缓存")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息
        
        Returns:
            统计信息字典
        """
        stats = {
            'runtime_stats': self.stats.copy(),
            'categories': {}
        }
        
        # 计算命中率
        total_requests = self.stats['hits'] + self.stats['misses']
        if total_requests > 0:
            stats['runtime_stats']['hit_rate'] = round(self.stats['hits'] / total_requests, 3)
        else:
            stats['runtime_stats']['hit_rate'] = 0
        
        # 统计各分类
        for category in ['research', 'outlines', 'style_genes']:
            category_dir = self.cache_dir / category
            if not category_dir.exists():
                continue
            
            files = list(category_dir.glob('*.json'))
            total_size = sum(f.stat().st_size for f in files)
            
            stats['categories'][category] = {
                'total_files': len(files),
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'ttl_seconds': self.config['ttl'].get(category, 3600)
            }
        
        return stats
    
    def get_size_mb(self) -> float:
        """
        获取缓存总大小（MB）
        
        Returns:
            缓存大小（MB）
        """
        if not self.cache_dir.exists():
            return 0.0
        
        total_size = 0
        for cache_file in self.cache_dir.rglob('*.json'):
            total_size += cache_file.stat().st_size
        
        return round(total_size / (1024 * 1024), 2)


# 全局缓存管理器实例
_global_cache_manager: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """
    获取全局缓存管理器实例
    
    Returns:
        CacheManager 实例
    """
    global _global_cache_manager
    
    if _global_cache_manager is None:
        # 尝试从配置服务获取配置
        try:
            from .config_service import config_service
            cache_config = config_service.get_config_by_category('cache')
            cache_dir = cache_config.get('cache_dir', '/tmp/landppt_cache')
            _global_cache_manager = CacheManager(cache_dir=cache_dir, config=cache_config)
        except Exception as e:
            logger.warning(f"无法加载缓存配置，使用默认配置: {e}")
            _global_cache_manager = CacheManager()
    
    return _global_cache_manager
