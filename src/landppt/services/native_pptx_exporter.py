
import os
import logging
from typing import List, Dict, Any, Optional
from io import BytesIO

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor
from ..api.models import SlideContent

try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

logger = logging.getLogger(__name__)

class NativePPTXExporter:
    """
    Exports project data directly to native PPTX elements (Textboxes, Shapes, etc.)
    instead of SVG images. This ensures 100% editability similar to Genspark/Gamma.
    """

    def __init__(self):
        self._playwright_available = PLAYWRIGHT_AVAILABLE

    def export(self, slides_data: List[Dict[str, Any]], output_path: str, template_path: str = None):
        """
        Generate a native PPTX file from slide data.
        """
        try:
            # Load template or create new presentation
            if template_path and os.path.exists(template_path):
                prs = Presentation(template_path)
            else:
                prs = Presentation()

            # Apply Theme (if available in first slide or metadata)
            # Try to extract theme info from the first slide's metadata if possible
            # or pass it as an argument
            
            # Define Layout Indices (Standard Office Layouts)
            # 0: Title, 1: Title & Content, 2: Section Header, 3: Two Content
            # 4: Comparison, 5: Title Only, 6: Blank
            LAYOUT_MAP = {
                "title": 0,
                "content": 1,
                "list": 1,
                "section": 2,
                "two_columns": 3,
                "comparison": 4,
                "image": 5,  # Use Title Only for image slides, add image manually
                "thankyou": 2, # Use Section Header style
                "agenda": 1,
                "conclusion": 2
            }

            for slide_data in slides_data:
                self._create_slide(prs, slide_data, LAYOUT_MAP)

            # Save the presentation
            prs.save(output_path)
            logger.info(f"Native PPTX exported successfully to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export native PPTX: {e}")
            raise e

    async def export_async(self, slides_data: List[Dict[str, Any]], output_path: str, template_path: str = None) -> bool:
        """
        Async export that can use HTML-driven rendering when html_content is available.
        Falls back to the basic native export when HTML is missing or Playwright is unavailable.
        """
        if self._has_html_content(slides_data):
            if not self._playwright_available:
                logger.warning("Playwright not available; falling back to basic native export.")
                return self.export(slides_data, output_path, template_path=template_path)

            try:
                return await self._export_from_html(slides_data, output_path, template_path=template_path)
            except Exception as e:
                logger.error(f"HTML-based native export failed, falling back to basic export: {e}")
                return self.export(slides_data, output_path, template_path=template_path)

        return self.export(slides_data, output_path, template_path=template_path)

    def _create_slide(self, prs, data: Dict[str, Any], layout_map: Dict[str, int]):
        """Create a single slide based on data type"""
        slide_type = data.get("type", "content")
        layout_idx = layout_map.get(slide_type, 1)
        
        # Add slide
        slide_layout = prs.slide_layouts[layout_idx]
        slide = prs.slides.add_slide(slide_layout)

        # 1. Set Title
        if slide.shapes.title and "title" in data:
            slide.shapes.title.text = data["title"]

        # 2. Set Subtitle / Content
        # Most layouts have a body placeholder at index 1
        body_shape = None
        if len(slide.placeholders) > 1:
            body_shape = slide.placeholders[1]

        if body_shape and hasattr(body_shape, "text_frame"):
            tf = body_shape.text_frame
            tf.clear()  # Clear default placeholder text

            # Add Main Content
            if "content" in data and data["content"]:
                p = tf.paragraphs[0]
                p.text = data["content"]
                p.font.size = Pt(18)

            # Add Bullet Points
            if "bullet_points" in data and isinstance(data["bullet_points"], list):
                for point in data["bullet_points"]:
                    p = tf.add_paragraph()
                    p.text = point
                    p.level = 0
                    p.font.size = Pt(18)
                    p.space_after = Pt(10)

        # 3. Handle Special Types
        if slide_type == "image" and "image_url" in data:
            # TODO: Download and insert image
            # For now, we just add a placeholder text
            if not body_shape:
                txBox = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(4))
                tf = txBox.text_frame
                tf.text = f"[Image Placeholder: {data['image_url']}]"

    def _apply_theme(self, prs, theme_config: Dict[str, Any]):
        """
        Apply basic theme settings (background color, fonts) to the master slide.
        This is a basic implementation to make the native export look less 'raw'.
        """
        if not theme_config:
            return

        # 1. Set Background Color
        bg_color = theme_config.get("background_color")
        if bg_color:
            self._set_presentation_background(prs, bg_color)

    def _set_presentation_background(self, prs, hex_color: str):
        """Set solid background color for all master slides"""
        from pptx.dml.color import RGBColor
        try:
            # Strip '#' if present
            hex_color = hex_color.lstrip('#')
            if len(hex_color) != 6:
                return
                
            rgb = RGBColor.from_string(hex_color)
            
            for master in prs.slide_masters:
                master.background.fill.solid()
                master.background.fill.fore_color.rgb = rgb
        except Exception as e:
            logger.warning(f"Failed to set background color: {e}")

    @staticmethod
    def _has_html_content(slides_data: List[Dict[str, Any]]) -> bool:
        return any(isinstance(s, dict) and s.get("html_content") for s in slides_data)

    async def _export_from_html(self, slides_data: List[Dict[str, Any]], output_path: str, template_path: str = None) -> bool:
        """
        Render each slide's HTML to a background image and overlay editable text boxes
        extracted from DOM layout (Playwright). This keeps visuals close to the web
        while preserving editability for text.
        """
        try:
            if template_path and os.path.exists(template_path):
                prs = Presentation(template_path)
            else:
                prs = Presentation()

            # Force 16:9 layout (matches 1280x720 capture)
            slide_width_in = 13.333
            slide_height_in = 7.5
            prs.slide_width = Inches(slide_width_in)
            prs.slide_height = Inches(slide_height_in)

            blank_layout = prs.slide_layouts[6] if len(prs.slide_layouts) > 6 else prs.slide_layouts[0]

            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        "--no-sandbox",
                        "--disable-setuid-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-gpu"
                    ]
                )
                page = await browser.new_page(viewport={"width": 1280, "height": 720})

                for slide_data in slides_data:
                    html = slide_data.get("html_content")
                    if not html:
                        # Fallback to basic slide if no html_content
                        self._create_basic_slide_from_outline(prs, slide_data, blank_layout)
                        continue

                    await page.set_content(html, wait_until="networkidle")
                    # Give charts and JS time to render
                    await page.wait_for_timeout(800)

                    extract = await page.evaluate(
                        """() => {
                            const shouldIgnore = (el) => {
                                if (!el) return true;
                                const tag = el.tagName ? el.tagName.toLowerCase() : '';
                                if (['script','style','noscript'].includes(tag)) return true;
                                if (el.closest('svg, canvas')) return true;
                                const cls = el.className || '';
                                if (typeof cls === 'string' && /(\\bfa\\b|\\bfas\\b|\\bfab\\b|\\bfar\\b)/.test(cls)) return true;
                                if (tag === 'i') return true;
                                return false;
                            };

                            const slideEl = document.querySelector('.slide') || document.body;
                            const slideRect = slideEl.getBoundingClientRect();

                            const results = [];
                            const walker = document.createTreeWalker(
                                document.body,
                                NodeFilter.SHOW_TEXT,
                                {
                                    acceptNode: (node) => {
                                        if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
                                        const el = node.parentElement;
                                        if (!el) return NodeFilter.FILTER_REJECT;
                                        if (shouldIgnore(el)) return NodeFilter.FILTER_REJECT;
                                        const style = window.getComputedStyle(el);
                                        if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
                                            return NodeFilter.FILTER_REJECT;
                                        }
                                        return NodeFilter.FILTER_ACCEPT;
                                    }
                                }
                            );

                            const uniqElements = new Set();

                            while (walker.nextNode()) {
                                const node = walker.currentNode;
                                const el = node.parentElement;
                                if (!el) continue;

                                const range = document.createRange();
                                range.selectNodeContents(node);
                                const rects = Array.from(range.getClientRects());
                                if (!rects.length) continue;

                                const rect = rects.reduce((acc, r) => ({
                                    left: Math.min(acc.left, r.left),
                                    top: Math.min(acc.top, r.top),
                                    right: Math.max(acc.right, r.right),
                                    bottom: Math.max(acc.bottom, r.bottom)
                                }), {left: rects[0].left, top: rects[0].top, right: rects[0].right, bottom: rects[0].bottom});

                                const width = rect.right - rect.left;
                                const height = rect.bottom - rect.top;
                                if (width < 2 || height < 2) continue;

                                const style = window.getComputedStyle(el);
                                const text = node.nodeValue.trim();
                                results.push({
                                    text,
                                    left: rect.left - slideRect.left,
                                    top: rect.top - slideRect.top,
                                    width,
                                    height,
                                    fontSize: parseFloat(style.fontSize || '16'),
                                    fontFamily: style.fontFamily || 'Arial',
                                    fontWeight: style.fontWeight || '400',
                                    color: style.color || 'rgb(0,0,0)',
                                    textAlign: style.textAlign || 'left',
                                    lineHeight: style.lineHeight || 'normal',
                                    elementTag: el.tagName
                                });

                                if (!uniqElements.has(el)) {
                                    uniqElements.add(el);
                                    el.setAttribute('data-hide-text', '1');
                                }
                            }

                            // Hide text content for background screenshot
                            const styleTag = document.createElement('style');
                            styleTag.textContent = '[data-hide-text=\"1\"]{color: transparent !important; text-shadow: none !important;}';
                            document.head.appendChild(styleTag);

                            return {
                                width: slideRect.width,
                                height: slideRect.height,
                                textBlocks: results
                            };
                        }"""
                    )

                    # Capture slide background without text
                    slide_el = await page.query_selector(".slide")
                    if slide_el:
                        image_bytes = await slide_el.screenshot(type="png")
                        slide_width_px = extract["width"]
                        slide_height_px = extract["height"]
                    else:
                        image_bytes = await page.screenshot(type="png")
                        slide_width_px = 1280
                        slide_height_px = 720

                    slide = prs.slides.add_slide(blank_layout)
                    img_stream = BytesIO(image_bytes)
                    slide.shapes.add_picture(
                        img_stream,
                        0,
                        0,
                        width=prs.slide_width,
                        height=prs.slide_height
                    )

                    self._overlay_text_blocks(
                        slide,
                        extract["textBlocks"],
                        slide_width_px,
                        slide_height_px,
                        slide_width_in,
                        slide_height_in
                    )

                await browser.close()

            prs.save(output_path)
            logger.info(f"HTML-native PPTX exported successfully to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export HTML-native PPTX: {e}")
            raise

    def _overlay_text_blocks(
        self,
        slide,
        text_blocks: List[Dict[str, Any]],
        slide_width_px: float,
        slide_height_px: float,
        slide_width_in: float,
        slide_height_in: float
    ) -> None:
        """Overlay editable text boxes based on extracted layout."""
        if not text_blocks:
            return

        x_scale = slide_width_in / max(slide_width_px, 1)
        y_scale = slide_height_in / max(slide_height_px, 1)

        for block in text_blocks:
            text = block.get("text", "").strip()
            if not text:
                continue

            left_in = block["left"] * x_scale
            top_in = block["top"] * y_scale
            width_in = max(block["width"] * x_scale, 0.05)
            height_in = max(block["height"] * y_scale, 0.05)

            tx = slide.shapes.add_textbox(
                Inches(left_in),
                Inches(top_in),
                Inches(width_in),
                Inches(height_in)
            )
            tf = tx.text_frame
            tf.clear()
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = text

            # Alignment
            align = (block.get("textAlign") or "left").lower()
            if "center" in align:
                p.alignment = PP_ALIGN.CENTER
            elif "right" in align:
                p.alignment = PP_ALIGN.RIGHT
            else:
                p.alignment = PP_ALIGN.LEFT

            # Font styling
            font = p.font
            font_name = self._clean_font_family(block.get("fontFamily"))
            if font_name:
                font.name = font_name

            font_size_px = block.get("fontSize") or 16
            try:
                font.size = Pt(float(font_size_px) * 0.75)
            except Exception:
                pass

            font_weight = str(block.get("fontWeight") or "").lower()
            if font_weight.isdigit():
                font.bold = int(font_weight) >= 600
            elif "bold" in font_weight:
                font.bold = True

            color = self._parse_css_color(block.get("color"))
            if color:
                font.color.rgb = color

    def _create_basic_slide_from_outline(self, prs, slide_data: Dict[str, Any], blank_layout):
        """Fallback slide creation for non-HTML data."""
        slide = prs.slides.add_slide(blank_layout)
        title = slide_data.get("title") or slide_data.get("text") or "Slide"
        tx = slide.shapes.add_textbox(Inches(0.8), Inches(0.6), Inches(12.0), Inches(1.0))
        p = tx.text_frame.paragraphs[0]
        p.text = title
        p.font.size = Pt(32)

        body = slide_data.get("content") or ""
        bullet_points = slide_data.get("bullet_points") or slide_data.get("content_points") or []
        if body or bullet_points:
            body_box = slide.shapes.add_textbox(Inches(0.9), Inches(1.8), Inches(11.8), Inches(5.2))
            tf = body_box.text_frame
            tf.word_wrap = True
            if body:
                tf.paragraphs[0].text = body
            for bp in bullet_points:
                p = tf.add_paragraph()
                p.text = str(bp)
                p.level = 0

    @staticmethod
    def _clean_font_family(font_family: Optional[str]) -> Optional[str]:
        if not font_family:
            return None
        primary = font_family.split(",")[0].strip()
        return primary.strip("'\"")

    @staticmethod
    def _parse_css_color(value: Optional[str]) -> Optional[RGBColor]:
        if not value:
            return None
        v = value.strip().lower()
        if v.startswith("rgb"):
            try:
                nums = v[v.find("(") + 1:v.find(")")].split(",")
                r = int(float(nums[0].strip()))
                g = int(float(nums[1].strip()))
                b = int(float(nums[2].strip()))
                return RGBColor(r, g, b)
            except Exception:
                return None
        if v.startswith("#") and len(v) in (4, 7):
            try:
                hexv = v[1:]
                if len(hexv) == 3:
                    hexv = "".join([c * 2 for c in hexv])
                r = int(hexv[0:2], 16)
                g = int(hexv[2:4], 16)
                b = int(hexv[4:6], 16)
                return RGBColor(r, g, b)
            except Exception:
                return None
        return None
