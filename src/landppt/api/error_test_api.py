"""
统一错误处理 - 快速测试示例
用于验证错误处理系统是否正常工作
"""

from fastapi import APIRouter
from ..core.errors import (
    AIServiceError,
    ValidationError,
    NotFoundError,
    TimeoutError,
    BusinessError
)

router = APIRouter(prefix="/api/test/errors", tags=["Error Testing"])


@router.get("/ai-error")
async def test_ai_error():
    """测试 AI 服务错误"""
    raise AIServiceError(
        message="AI provider returned error",
        user_message="AI 服务暂时不可用，请稍后重试",
        provider="openai",
        model="gpt-4"
    )


@router.get("/validation-error")
async def test_validation_error():
    """测试验证错误"""
    raise ValidationError(
        message="Topic field is required",
        user_message="请提供主题",
        field="topic"
    )


@router.get("/not-found")
async def test_not_found():
    """测试未找到错误"""
    raise NotFoundError(
        message="Project with id 'test123' not found",
        user_message="请求的项目不存在",
        resource_type="project"
    )


@router.get("/timeout")
async def test_timeout():
    """测试超时错误"""
    raise TimeoutError(
        message="AI request timeout after 30 seconds",
        user_message="请求超时，请稍后重试",
        timeout_seconds=30
    )


@router.get("/general-exception")
async def test_general_exception():
    """测试普通异常（会被自动转换）"""
    raise Exception("This is a general exception for testing")


@router.get("/business-error")
async def test_business_error():
    """测试业务逻辑错误"""
    raise BusinessError(
        message="Insufficient slides for PPT generation",
        user_message="幻灯片数量不足，至少需要 3 页"
    )


@router.get("/success")
async def test_success():
    """测试成功响应"""
    return {
        "success": True,
        "message": "测试成功！错误处理系统正常工作",
        "data": {
            "timestamp": "2026-02-02T01:30:00Z",
            "system": "error_handling"
        }
    }
