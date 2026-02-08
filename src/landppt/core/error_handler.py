"""
LandPPT 错误处理器
提供统一的错误捕获、转换和响应构建
"""

import logging
import traceback
from typing import Dict, Any, Optional
from fastapi import Request
from fastapi.responses import JSONResponse

from .errors import (
    AppError,
    InternalError,
    AIServiceError,
    ValidationError,
    NotFoundError,
)

logger = logging.getLogger(__name__)


def build_error_response(
    error: AppError,
    include_traceback: bool = False,
    request_id: Optional[str] = None
) -> Dict[str, Any]:
    """
    构建标准的错误响应格式
    
    Args:
        error: AppError 实例
        include_traceback: 是否包含堆栈跟踪（开发模式）
        request_id: 请求 ID
        
    Returns:
        标准格式的错误响应字典
    """
    response = error.to_dict()
    
    # 添加请求 ID
    if request_id:
        response["error"]["request_id"] = request_id
    
    # 开发模式下添加堆栈跟踪
    if include_traceback:
        response["error"]["traceback"] = traceback.format_exc()
    
    # 记录错误日志
    logger.error(
        f"[{error.error_id}] {error.error_code}: {error.message}",
        extra={
            "error_id": error.error_id,
            "error_code": error.error_code,
            "status_code": error.status_code,
            "details": error.details
        }
    )
    
    return response


def convert_exception_to_app_error(exc: Exception) -> AppError:
    """
    将标准异常转换为 AppError
    
    Args:
        exc: 标准异常
        
    Returns:
        转换后的 AppError
    """
    error_message = str(exc)
    
    # 已经是 AppError，直接返回
    if isinstance(exc, AppError):
        return exc
    
    # 根据异常类型转换
    if "timeout" in error_message.lower():
        return AIServiceError(
            message=f"Request timeout: {error_message}",
            user_message="请求超时，请稍后重试"
        )
    
    if "api" in error_message.lower() and "key" in error_message.lower():
        return AIServiceError(
            message=f"API key error: {error_message}",
            user_message="AI 服务配置错误，请联系管理员"
        )
    
    if "rate" in error_message.lower() and "limit" in error_message.lower():
        return AIServiceError(
            message=f"Rate limit exceeded: {error_message}",
            user_message="AI 请求过于频繁，请稍后再试"
        )
    
    if "not found" in error_message.lower():
        return NotFoundError(
            message=error_message,
            user_message="请求的资源不存在"
        )
    
    if "validation" in error_message.lower() or "invalid" in error_message.lower():
        return ValidationError(
            message=error_message,
            user_message="输入信息有误，请检查后重试"
        )
    
    # 默认转换为内部错误
    return InternalError(
        message=f"Unexpected error: {error_message}",
        user_message="系统发生了一个错误，我们正在处理"
    )


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """
    FastAPI AppError 异常处理器
    
    Args:
        request: FastAPI Request
        exc: AppError 实例
        
    Returns:
        JSON 错误响应
    """
    # 从请求中获取 request_id（如果有中间件设置）
    request_id = getattr(request.state, 'request_id', None)
    
    # 判断是否是开发模式
    import os
    is_debug = os.getenv("DEBUG", "false").lower() == "true"
    
    response_data = build_error_response(
        error=exc,
        include_traceback=is_debug,
        request_id=request_id
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content=response_data
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    FastAPI 通用异常处理器
    处理所有未被捕获的异常
    
    Args:
        request: FastAPI Request
        exc: 异常实例
        
    Returns:
        JSON 错误响应
    """
    # 记录原始异常
    logger.exception("Unhandled exception occurred", exc_info=exc)
    
    # 转换为 AppError
    app_error = convert_exception_to_app_error(exc)
    
    # 使用 AppError 处理器
    return await app_error_handler(request, app_error)


def handle_streaming_error(error: Exception, context: str = "") -> Dict[str, Any]:
    """
    处理流式响应中的错误
    返回适合 Server-Sent Events 的错误格式
    
    Args:
        error: 异常
        context: 错误上下文
        
    Returns:
        SSE 格式的错误数据
    """
    app_error = convert_exception_to_app_error(error) if not isinstance(error, AppError) else error
    
    # 记录错误
    logger.error(
        f"[{context}] Streaming error: {app_error.message}",
        extra={"error_id": app_error.error_id}
    )
    
    return {
        "type": "error",
        "error": {
            "code": app_error.error_code,
            "message": app_error.user_message,
            "error_id": app_error.error_id,
            "details": app_error.details
        }
    }


class ErrorContext:
    """错误上下文管理器，用于捕获和转换错误"""
    
    def __init__(
        self,
        context_name: str,
        user_message: Optional[str] = None,
        error_class: type = InternalError
    ):
        """
        初始化错误上下文
        
        Args:
            context_name: 上下文名称（用于日志）
            user_message: 自定义的用户消息
            error_class: 要转换成的错误类
        """
        self.context_name = context_name
        self.user_message = user_message
        self.error_class = error_class
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            return True
        
        # 如果已经是 AppError，不需要转换
        if isinstance(exc_val, AppError):
            return False
        
        # 转换异常
        logger.error(
            f"Error in context '{self.context_name}': {exc_val}",
            exc_info=True
        )
        
        # 抛出转换后的异常
        converted_error = self.error_class(
            message=f"Error in {self.context_name}: {str(exc_val)}",
            user_message=self.user_message
        )
        raise converted_error from exc_val


# 便捷的错误处理装饰器
def handle_errors(
    context_name: str,
    user_message: Optional[str] = None,
    error_class: type = InternalError
):
    """
    错误处理装饰器
    
    Args:
        context_name: 上下文名称
        user_message: 用户消息
        error_class: 错误类
        
    Example:
        @handle_errors("outline_generation", "生成大纲时发生错误")
        async def generate_outline(...):
            ...
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except AppError:
                # AppError 直接抛出
                raise
            except Exception as e:
                # 转换为指定的错误类
                logger.error(
                    f"Error in {context_name}: {str(e)}",
                    exc_info=True
                )
                raise error_class(
                    message=f"Error in {context_name}: {str(e)}",
                    user_message=user_message or f"{context_name} 失败"
                ) from e
        
        return wrapper
    return decorator
