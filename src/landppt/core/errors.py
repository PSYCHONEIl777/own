"""
LandPPT 错误类定义
提供统一的错误分类和错误信息
"""

from datetime import datetime
from typing import Optional, Dict, Any
import uuid


def generate_error_id() -> str:
    """生成唯一的错误 ID"""
    return f"err_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}"


class AppError(Exception):
    """应用错误基类"""
    
    def __init__(
        self,
        message: str,
        user_message: Optional[str] = None,
        error_code: Optional[str] = None,
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        初始化应用错误
        
        Args:
            message: 技术性错误消息（用于日志和开发）
            user_message: 用户友好的错误消息
            error_code: 错误代码（用于分类）
            status_code: HTTP 状态码
            details: 额外的错误详情
        """
        super().__init__(message)
        self.message = message
        self.user_message = user_message or self._default_user_message()
        self.error_code = error_code or self.__class__.__name__.upper()
        self.status_code = status_code
        self.details = details or {}
        self.error_id = generate_error_id()
        self.timestamp = datetime.now()
    
    def _default_user_message(self) -> str:
        """默认的用户友好消息"""
        return "发生了一个错误，请稍后重试"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "success": False,
            "error": {
                "code": self.error_code,
                "message": self.message,
                "user_message": self.user_message,
                "details": self.details,
                "error_id": self.error_id,
                "timestamp": self.timestamp.isoformat()
            }
        }


# ==================== 用户输入错误 (4xx) ====================

class ValidationError(AppError):
    """验证错误 - 用户输入不符合要求"""
    
    def __init__(self, message: str, field: Optional[str] = None, **kwargs):
        super().__init__(
            message=message,
            status_code=400,
            details={"field": field} if field else {},
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "输入信息有误，请检查后重试"


class AuthenticationError(AppError):
    """认证错误 - 用户未登录或认证失败"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            status_code=401,
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "请先登录后再进行操作"


class PermissionError(AppError):
    """权限错误 - 用户无权限执行操作"""
    
    def __init__(self, message: str, required_permission: Optional[str] = None, **kwargs):
        super().__init__(
            message=message,
            status_code=403,
            details={"required_permission": required_permission} if required_permission else {},
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "您没有权限执行此操作"


class NotFoundError(AppError):
    """资源未找到错误"""
    
    def __init__(self, message: str, resource_type: Optional[str] = None, **kwargs):
        super().__init__(
            message=message,
            status_code=404,
            details={"resource_type": resource_type} if resource_type else {},
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "请求的资源不存在"


# ==================== 业务逻辑错误 (4xx) ====================

class BusinessError(AppError):
    """业务逻辑错误 - 不符合业务规则"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            status_code=400,
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "操作不符合业务规则"


class RateLimitError(AppError):
    """限流错误 - 请求过于频繁"""
    
    def __init__(self, message: str, retry_after: Optional[int] = None, **kwargs):
        super().__init__(
            message=message,
            status_code=429,
            details={"retry_after": retry_after} if retry_after else {},
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "请求过于频繁，请稍后再试"


# ==================== 系统错误 (5xx) ====================

class InternalError(AppError):
    """内部错误 - 系统内部发生未预期的错误"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            status_code=500,
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "系统发生了一个错误，我们正在处理"


class AIServiceError(AppError):
    """AI 服务错误 - AI provider 调用失败"""
    
    def __init__(
        self,
        message: str,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        **kwargs
    ):
        details = kwargs.pop('details', {})
        if provider:
            details['provider'] = provider
        if model:
            details['model'] = model
        
        super().__init__(
            message=message,
            status_code=503,
            details=details,
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "AI 服务暂时不可用，请稍后重试"


class DatabaseError(AppError):
    """数据库错误"""
    
    def __init__(self, message: str, **kwargs):
        super().__init__(
            message=message,
            status_code=500,
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "数据存储服务暂时不可用"


class NetworkError(AppError):
    """网络错误 - 外部服务请求失败"""
    
    def __init__(self, message: str, url: Optional[str] = None, **kwargs):
        super().__init__(
            message=message,
            status_code=503,
            details={"url": url} if url else {},
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "网络连接失败，请检查网络后重试"


class TimeoutError(AppError):
    """超时错误"""
    
    def __init__(self, message: str, timeout_seconds: Optional[int] = None, **kwargs):
        super().__init__(
            message=message,
            status_code=504,
            details={"timeout_seconds": timeout_seconds} if timeout_seconds else {},
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "请求超时，请稍后重试"


class ExternalAPIError(AppError):
    """第三方 API 错误"""
    
    def __init__(
        self,
        message: str,
        service_name: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            status_code=502,
            details={"service_name": service_name} if service_name else {},
            **kwargs
        )
    
    def _default_user_message(self) -> str:
        return "外部服务暂时不可用，请稍后重试"


# ==================== 错误消息映射 ====================

AI_ERROR_MESSAGES = {
    "timeout": "AI 服务响应超时，请稍后重试",
    "rate_limit": "AI 请求过于频繁，请稍后再试",
    "invalid_api_key": "AI 服务配置错误，请联系管理员",
    "model_not_available": "所选 AI 模型暂时不可用，请尝试其他模型",
    "content_filter": "生成内容被安全过滤，请调整需求后重试",
    "context_too_long": "输入内容过长，请精简后重试",
    "provider_error": "AI 服务提供商出现错误",
}

BUSINESS_ERROR_MESSAGES = {
    "project_not_found": "项目不存在或已被删除",
    "invalid_outline": "大纲格式不正确，请重新生成",
    "insufficient_slides": "幻灯片数量不足",
    "template_not_found": "模板不存在",
    "invalid_file_format": "不支持的文件格式",
    "file_too_large": "文件大小超过限制",
}


def get_user_friendly_message(error_type: str, default: str = None) -> str:
    """
    获取用户友好的错误消息
    
    Args:
        error_type: 错误类型
        default: 默认消息
        
    Returns:
        用户友好的错误消息
    """
    all_messages = {**AI_ERROR_MESSAGES, **BUSINESS_ERROR_MESSAGES}
    return all_messages.get(error_type, default or "发生了一个错误")
