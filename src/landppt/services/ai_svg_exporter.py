
import os
import logging
import json
import asyncio
import subprocess
import shutil
import base64
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches

from ..ai import get_ai_provider, AIMessage, MessageRole, ImageContent, TextContent
from ..core.config import ai_config
try:
    from ..services.pyppeteer_pdf_converter import get_pdf_converter
except ImportError:
    get_pdf_converter = None

logger = logging.getLogger(__name__)

# Path to ppt-master tools
PPT_MASTER_TOOLS_PATH = Path("/Users/neil/Documents/untitled folder/ppt-master-temp/ppt-master-full/tools")

class AISVGExporter:
    """
    Exports a project to PPTX by regenerating each slide as an SVG using AI,
    then using ppt-master's tool to compile the PPTX.
    Supports Style Context Injection and Vision (Multimodal).
    """

    def __init__(self):
        self.ai_provider = get_ai_provider(ai_config.default_ai_provider)
    
    def _supports_vision(self) -> bool:
        """Check if current AI provider supports vision/multimodal input."""
        # Check if provider has a base_url that indicates Minimax (which doesn't support vision)
        config = getattr(self.ai_provider, 'config', {})
        base_url = config.get('base_url', '')
        
        # Minimax via Anthropic API doesn't support multimodal
        if base_url and 'minimax' in base_url.lower():
            logger.info("Vision mode disabled: Minimax provider doesn't support multimodal")
            return False
        
        # OpenAI and native Anthropic support vision
        return True

    async def export_project(self, project, output_path: str, style_context: dict = None, enable_vision: bool = False, progress_callback=None) -> bool:
        """
        Main entry point: Export project to PPTX with AI-generated SVGs.
        
        Args:
            progress_callback: Optional async callable(progress: float, message: str) to report progress
        """
        try:
            slides_data = project.slides_data or []
            total_slides = len(slides_data)
            
            # Early exit if no slides
            if total_slides == 0:
                logger.warning("No slides to export")
                return False

            # Check if provider supports vision mode
            if enable_vision and not self._supports_vision():
                logger.warning("Disabling vision mode: current AI provider doesn't support multimodal")
                enable_vision = False

            logger.info(f"Starting AI SVG Export for project {project.project_id} (Vision={enable_vision})")


            # Report initial progress
            if progress_callback:
                await progress_callback(5, f"准备处理 {total_slides} 张幻灯片...")


            # Create a temporary directory structure mimicking ppt-master project
            import tempfile
            with tempfile.TemporaryDirectory() as temp_dir:
                project_path = Path(temp_dir)
                svg_output_dir = project_path / "svg_output"
                svg_output_dir.mkdir(parents=True, exist_ok=True)
                
                # Temp dir for screenshots/html if needed
                resource_dir = project_path / "resources"
                resource_dir.mkdir(exist_ok=True)

                # Track progress
                completed_count = 0
                completed_lock = asyncio.Lock()
                
                async def process_with_progress(slide, index):
                    nonlocal completed_count
                    result = await self._process_slide(slide, index, total_slides, svg_output_dir, resource_dir, style_context, enable_vision)
                    
                    # Update progress after each slide
                    async with completed_lock:
                        completed_count += 1
                        if progress_callback:
                            # Progress: 10% - 80% for slides, reserve 80-100% for PPTX assembly
                            slide_progress = 10 + (completed_count / total_slides) * 70
                            await progress_callback(slide_progress, f"已完成 {completed_count}/{total_slides} 张幻灯片")
                    
                    return result

                # Generate SVGs concurrently with limited concurrency
                concurrency = 3 if enable_vision else 5
                semaphore = asyncio.Semaphore(concurrency)

                async def sem_task(slide, index):
                    async with semaphore:
                        return await process_with_progress(slide, index)

                tasks = [sem_task(slide, i) for i, slide in enumerate(slides_data)]
                results = await asyncio.gather(*tasks)
                
                # Check if we generated SVGs
                generated_count = sum(1 for _, path in results if path)
                if generated_count == 0:
                    logger.error("No SVGs generated")
                    return False

                # Report PPTX assembly phase
                if progress_callback:
                    await progress_callback(85, "正在组装 PPTX 文件...")


                # Now call ppt-master's svg_to_pptx.py
                script_path = PPT_MASTER_TOOLS_PATH / "svg_to_pptx.py"
                if not script_path.exists():
                     logger.error(f"ppt-master script not found at {script_path}")
                     return False

                env = os.environ.copy()
                env["PYTHONPATH"] = str(PPT_MASTER_TOOLS_PATH) + os.pathsep + env.get("PYTHONPATH", "")

                try:
                    # Run subprocess
                    cmd = [
                        "python3", 
                        str(script_path), 
                        str(project_path),
                        "-o", 
                        output_path
                    ]
                    
                    logger.info(f"Running command: {' '.join(cmd)}")
                    # Use run_blocking_io to avoid blocking async loop
                    from ..utils.thread_pool import run_blocking_io
                    
                    def run_cmd():
                        return subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=str(PPT_MASTER_TOOLS_PATH.parent))

                    proc = await run_blocking_io(run_cmd)

                    if proc.returncode != 0:
                        logger.error(f"svg_to_pptx failed: {proc.stderr}")
                        return False
                    
                    logger.info("svg_to_pptx completed successfully")
                    return True

                except Exception as e:
                    logger.error(f"Subprocess call failed: {e}")
                    return False

        except Exception as e:
            logger.error(f"AI SVG Export failed: {e}")
            return False

    async def _process_slide(self, slide_data, index, total, output_dir: Path, resource_dir: Path, style_context: dict, enable_vision: bool):
        """
        Process a single slide: Gen Screenshot (optional) -> Gen SVG -> Save File
        """
        try:
            content_summary = {
                "title": slide_data.get('title', ''),
                "points": slide_data.get('points', []), 
                "raw_text": self._extract_text_from_html(slide_data.get('html_content', ''))
            }

            image_url = None
            if enable_vision and get_pdf_converter:
                # 1. Save HTML to temp file
                html_content = slide_data.get('html_content', '')
                # Wrap with basic HTML structure for better rendering
                full_html = f"""
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <script src="https://cdn.tailwindcss.com"></script>
                    <style>
                        body {{ margin: 0; padding: 0; width: 1280px; height: 720px; overflow: hidden; }}
                        /* Force visible */
                        * {{ visibility: visible !important; }}
                    </style>
                </head>
                <body>
                    {html_content}
                </body>
                </html>
                """
                
                temp_html_path = resource_dir / f"slide_{index}.html"
                temp_png_path = resource_dir / f"slide_{index}.png"
                
                with open(temp_html_path, "w", encoding="utf-8") as f:
                    f.write(full_html)
                
                # 2. Take screenshot
                converter = get_pdf_converter()
                success = await converter.screenshot_html(
                    str(temp_html_path), 
                    str(temp_png_path),
                    width=1280, 
                    height=720,
                    wait_for_stable=True
                )
                
                if success and temp_png_path.exists():
                    # Read as base64
                    with open(temp_png_path, "rb") as img_f:
                        img_data = base64.b64encode(img_f.read()).decode('utf-8')
                        image_url = f"data:image/png;base64,{img_data}"

            # Generate SVG
            svg_code = await self._generate_svg_code(content_summary, index + 1, style_context, image_url)
            svg_code = self._clean_svg_code(svg_code)

            if not svg_code:
                return index, None

            # Naming convention: 01_Title.svg
            safe_title = "".join([c for c in content_summary['title'] if c.isalnum() or c in (' ','-','_')]).strip().replace(' ', '_')
            if not safe_title: safe_title = f"Slide_{index+1}"
            
            filename = f"{index+1:02d}_{safe_title}.svg"
            file_path = output_dir / filename
            
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(svg_code)
            
            return index, file_path

        except Exception as e:
            logger.error(f"Error processing slide {index}: {e}")
            return index, None

    async def _generate_svg_code(self, content: dict, slide_num: int, style_context: dict = None, image_url: str = None) -> str:
        """
        Call LLM to generate SVG
        """
        
        # Build Style Instructions
        style_instr = ""
        if style_context:
            theme = style_context.get('themeName', 'Default')
            colors = style_context.get('colors', [])
            style_instr += f"\nDESIGN CONTEXT FROM USER:\n- Theme Name: {theme}\n"
            if colors:
                style_instr += f"- Primary Colors: {', '.join(colors)}\n"
                style_instr += f"- PLEASE USE THESE COLORS in your SVG design (rect fills, text colors).\n"
        
        prompt_text = f"""
You are an expert SVG coder (Role: Executor).
Create a high-quality SVG slide (1280x720) for the following content.

Slide Information:
- Title: {content['title']}
- Content: {content['raw_text']}
- Slide Number: {slide_num}
{style_instr}

STRICT TECHNICAL RULES (to ensure PPT compatibility):
1. Canvas Size: width="1280" height="720" viewBox="0 0 1280 720".
2. NO 'style' tags, NO CSS classes. Use inline attributes only.
3. NO 'foreignObject', 'clipPath', 'mask', 'filter'. (PPTX doesn't support them well).
4. NO 'rgba()' colors. Use hex (e.g. fill="#FFFFFF") and 'fill-opacity="0.5"'.
5. Use <rect> for background.
6. Use <tspan> for multi-line text (PPT doesn't wrap text automatically in SVG).
7. Font family: 'Microsoft YaHei', 'Arial', sans-serif.

Design Requirements:
- Professional, clean layout.
- Use visual hierarchy (Title large, content smaller).
- Add simple decorative shapes (circles, lines) to make it look designed.

Return ONLY the SVG code. Start with <svg ...> and end with </svg>.
"""
        
        user_content = []
        
        # If Vision Enabled and Image Available, add image
        if image_url:
            user_content.append(TextContent(text="Please RECREATE the design of the attached slide image as closely as possible using pure SVG."))
            user_content.append(ImageContent(image_url={"url": image_url}))
            user_content.append(TextContent(text=prompt_text))
        else:
            user_content = prompt_text # Simple string fallback or TextContent list

        messages = [
            AIMessage(role=MessageRole.SYSTEM, content="You are a SVG generation expert."),
            AIMessage(role=MessageRole.USER, content=user_content)
        ]

        try:
            response = await self.ai_provider.chat_completion(
                messages=messages,
                max_tokens=2500,
                temperature=0.7
            )
            return response.content
        except Exception as e:
            logger.error(f"LLM SVG Gen failed: {e}")
            return ""

    def _clean_svg_code(self, text: str) -> str:
        """Strip markdown code blocks"""
        text = text.strip()
        # Remove code fences
        import re
        text = re.sub(r'^```[a-z]*\s*', '', text, flags=re.MULTILINE)
        text = re.sub(r'\s*```$', '', text, flags=re.MULTILINE)
        
        # Find start of <svg
        start = text.find("<svg")
        end = text.rfind("</svg>")
        if start != -1 and end != -1:
            return text[start:end+6]
        return text

    def _extract_text_from_html(self, html: str) -> str:
        """Simple HTML text extraction"""
        if not html: return ""
        import re
        text = re.sub('<[^<]+?>', ' ', html)
        return " ".join(text.split())

