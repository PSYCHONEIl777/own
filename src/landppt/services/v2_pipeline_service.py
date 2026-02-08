"""V2 pipeline service.

This service isolates a minimal end-to-end flow for 2.0 development:
outline generation -> template generation -> first N slide HTML generation.
"""

import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from ..api.models import PPTGenerationRequest
from .service_instances import get_ppt_service
from .progress_tracker import progress_tracker

logger = logging.getLogger(__name__)


class V2PipelineService:
    """Orchestrates a minimal V2 generation flow without touching 1.0 routes."""

    def __init__(self) -> None:
        self.ppt_service = get_ppt_service()

    @staticmethod
    def _extract_content_points(content: Any) -> List[str]:
        if not content:
            return []
        if isinstance(content, list):
            return [str(item).strip() for item in content if str(item).strip()]
        text = str(content)
        points: List[str] = []
        for line in text.splitlines():
            clean = line.strip()
            if clean.startswith(("-", "*", "•")):
                clean = clean[1:].strip()
            if clean:
                points.append(clean)
        return points[:6]

    @staticmethod
    def _normalize_outline_slide(slide: Dict[str, Any], index: int) -> Dict[str, Any]:
        title = str(slide.get("title") or f"第{index}页").strip()
        slide_type = str(slide.get("type") or "content").strip()
        subtitle = str(slide.get("subtitle") or "").strip()
        content = str(slide.get("content") or "").strip()
        bullet_points = slide.get("bullet_points") or []
        content_points = []
        if isinstance(bullet_points, list) and bullet_points:
            content_points = [str(p).strip() for p in bullet_points if str(p).strip()]
        if not content_points:
            content_points = V2PipelineService._extract_content_points(content)
        return {
            "title": title,
            "slide_type": slide_type,
            "subtitle": subtitle,
            "content": content,
            "content_points": content_points,
        }

    @staticmethod
    def _build_template_prompt(topic: str, scenario: str, requirements: Optional[str], custom_prompt: Optional[str]) -> str:
        if custom_prompt and custom_prompt.strip():
            return custom_prompt.strip()
        req_text = (requirements or "").strip()
        if req_text:
            return f"主题：{topic}\n场景：{scenario}\n要求：{req_text}\n请生成专业简洁、可用于商业演示的模板。"
        return f"主题：{topic}\n场景：{scenario}\n请生成专业简洁、可用于商业演示的模板。"

    async def run_pipeline(
        self,
        *,
        task_id: Optional[str],
        scenario: str,
        topic: str,
        requirements: Optional[str],
        language: str,
        max_slides: int,
        use_ai_template: bool,
        template_prompt: Optional[str],
        target_audience: Optional[str],
        ppt_style: str,
    ) -> Dict[str, Any]:
        metrics: Dict[str, float] = {}
        warnings: List[str] = []

        overall_start = time.perf_counter()

        # Initialize progress tracking if task_id provided
        project_id = f"v2-{uuid.uuid4().hex[:12]}"
        if task_id:
            # Create task in progress tracker
            estimated_total = 3 + (max_slides if max_slides else 5)  # outline + template + slides
            progress_tracker.create_task(task_id, project_id, estimated_total)
            # Broadcast initial progress
            await progress_tracker.update_progress(
                task_id,
                status="running",
                message="开始生成大纲..."
            )

        outline_start = time.perf_counter()
        outline_request = PPTGenerationRequest(
            scenario=scenario,
            topic=topic,
            requirements=requirements,
            language=language,
            target_audience=target_audience,
            ppt_style=ppt_style,
        )
        outline = await self.ppt_service.generate_outline(outline_request)
        metrics["outline_seconds"] = round(time.perf_counter() - outline_start, 3)

        # Broadcast outline completed
        if task_id:
            await progress_tracker.update_progress(
                task_id,
                message="大纲生成完成",
                completed_slides=1
            )

        outline_slides = list(outline.slides or [])
        selected_slides = outline_slides[:max(1, max_slides)]
        total_slides = len(selected_slides)

        template: Optional[Dict[str, Any]] = None
        template_start = time.perf_counter()
        if use_ai_template:
            # Broadcast template generation start
            if task_id:
                await progress_tracker.update_progress(
                    task_id,
                    message="正在生成模板..."
                )
            try:
                template = await self.ppt_service.global_template_service.generate_template_with_ai(
                    prompt=self._build_template_prompt(topic, scenario, requirements, template_prompt),
                    template_name=f"V2-{topic[:24]}",
                    description="LandPPT 2.0 pipeline generated template",
                    tags=["v2", "pipeline", scenario],
                    generation_mode="text_only",
                )
            except Exception as exc:  # noqa: BLE001
                logger.warning("V2 template generation failed, fallback to no-template mode: %s", exc)
                warnings.append(f"模板生成失败，已降级为默认生成: {exc}")
                template = None
        metrics["template_seconds"] = round(time.perf_counter() - template_start, 3)

        # Broadcast template completed (or skipped)
        if task_id:
            await progress_tracker.update_progress(
                task_id,
                message="模板生成完成" if template else "跳过模板生成",
                completed_slides=2 if template else 1
            )

        confirmed_requirements = {
            "project_id": f"v2-{uuid.uuid4().hex[:12]}",
            "topic": topic,
            "type": scenario,
            "target_audience": target_audience or "",
            "ppt_style": ppt_style,
            "language": language,
            "requirements": requirements or "",
        }

        slide_items: List[Dict[str, Any]] = []
        slide_html_blocks: List[Dict[str, Any]] = []

        slides_start = time.perf_counter()
        for idx, raw_slide in enumerate(selected_slides, start=1):
            # Broadcast slide generation progress
            if task_id:
                slide_title = raw_slide.get("title", f"第{idx}页")
                await progress_tracker.update_progress(
                    task_id,
                    message=f"正在生成第 {idx}/{total_slides} 页...",
                    current_slide=idx,
                    current_slide_title=slide_title
                )

            slide_payload = self._normalize_outline_slide(raw_slide, idx)
            try:
                if template and template.get("html_template"):
                    html_content = await self.ppt_service._generate_slide_with_template(  # pylint: disable=protected-access
                        slide_data=slide_payload,
                        template={
                            "template_name": template.get("template_name", "V2 Template"),
                            "html_template": template.get("html_template", ""),
                        },
                        page_number=idx,
                        total_pages=total_slides,
                        confirmed_requirements=confirmed_requirements,
                    )
                else:
                    html_content = await self.ppt_service._generate_single_slide_html_with_prompts(  # pylint: disable=protected-access
                        slide_data=slide_payload,
                        confirmed_requirements=confirmed_requirements,
                        page_number=idx,
                        total_pages=total_slides,
                        template_html=None,
                    )
            except Exception as exc:  # noqa: BLE001
                logger.warning("V2 slide generation failed on page %s: %s", idx, exc)
                warnings.append(f"第{idx}页生成失败，已使用兜底模板: {exc}")
                html_content = self.ppt_service._generate_fallback_slide_html(  # pylint: disable=protected-access
                    slide_payload,
                    idx,
                    total_slides,
                )

            slide_items.append(
                {
                    "index": idx,
                    "title": slide_payload.get("title"),
                    "slide_type": slide_payload.get("slide_type"),
                    "content_points": slide_payload.get("content_points", []),
                    "html_content": html_content,
                }
            )
            slide_html_blocks.append(
                {
                    "page_number": idx,
                    "title": slide_payload.get("title"),
                    "html_content": html_content,
                    "slide_type": slide_payload.get("slide_type"),
                    "content_points": slide_payload.get("content_points", []),
                }
            )

        metrics["slides_seconds"] = round(time.perf_counter() - slides_start, 3)

        combine_start = time.perf_counter()
        final_html = self.ppt_service._combine_slides_to_full_html(  # pylint: disable=protected-access
            slide_html_blocks,
            outline.title,
        )
        metrics["combine_seconds"] = round(time.perf_counter() - combine_start, 3)
        metrics["total_seconds"] = round(time.perf_counter() - overall_start, 3)

        # Broadcast completion
        if task_id:
            await progress_tracker.complete_task(task_id, "PPT 生成完成!")

        return {
            "success": True,
            "outline": {
                "title": outline.title,
                "slides": selected_slides,
                "metadata": outline.metadata,
                "source_total_slides": len(outline_slides),
                "selected_slides": total_slides,
            },
            "template": template,
            "slides": slide_items,
            "final_html": final_html,
            "metrics": metrics,
            "warnings": warnings,
        }


_v2_pipeline_service: Optional[V2PipelineService] = None


def get_v2_pipeline_service() -> V2PipelineService:
    """Get singleton V2 pipeline service."""
    global _v2_pipeline_service
    if _v2_pipeline_service is None:
        _v2_pipeline_service = V2PipelineService()
    return _v2_pipeline_service
