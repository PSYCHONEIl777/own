"""LandPPT 2.0 isolated pipeline API.

This router is intentionally isolated from 1.0 routes so we can iterate safely.
"""

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..auth.middleware import get_current_user_required
from ..database.models import User
from ..services.v2_pipeline_service import get_v2_pipeline_service

router = APIRouter(prefix="/api/v2", tags=["LandPPT V2"])


class V2PipelineRunRequest(BaseModel):
    scenario: str = Field(default="general", description="PPT scene")
    topic: str = Field(..., min_length=1, description="Presentation topic")
    requirements: Optional[str] = Field(default=None, description="Extra requirements")
    language: str = Field(default="zh", description="Language")
    max_slides: int = Field(default=3, ge=1, le=20, description="How many slides to generate in V2 run")
    use_ai_template: bool = Field(default=True, description="Whether to generate an AI template first")
    template_prompt: Optional[str] = Field(default=None, description="Template-specific prompt override")
    target_audience: Optional[str] = Field(default=None, description="Audience profile")
    ppt_style: str = Field(default="general", description="PPT style")
    task_id: Optional[str] = Field(default=None, description="Task ID for WebSocket progress tracking")


class V2OutlinePayload(BaseModel):
    title: str
    slides: List[Dict[str, Any]]
    metadata: Dict[str, Any]
    source_total_slides: int
    selected_slides: int


class V2SlidePayload(BaseModel):
    index: int
    title: str
    slide_type: str
    content_points: List[str]
    html_content: str


class V2PipelineRunResponse(BaseModel):
    success: bool
    outline: V2OutlinePayload
    template: Optional[Dict[str, Any]] = None
    slides: List[V2SlidePayload]
    final_html: str
    metrics: Dict[str, float]
    warnings: List[str] = []


@router.get("/health")
async def v2_health(user: User = Depends(get_current_user_required)):
    return {"status": "healthy", "module": "landppt-v2", "user": user.username}


@router.post("/pipeline/run", response_model=V2PipelineRunResponse)
async def run_v2_pipeline(
    request: V2PipelineRunRequest,
    user: User = Depends(get_current_user_required),
):
    try:
        service = get_v2_pipeline_service()
        result = await service.run_pipeline(
            task_id=request.task_id,
            scenario=request.scenario,
            topic=request.topic,
            requirements=request.requirements,
            language=request.language,
            max_slides=request.max_slides,
            use_ai_template=request.use_ai_template,
            template_prompt=request.template_prompt,
            target_audience=request.target_audience,
            ppt_style=request.ppt_style,
        )
        return result
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"V2 pipeline failed: {exc}") from exc
