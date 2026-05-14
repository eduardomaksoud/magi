import base64
import json
import tempfile
from pathlib import Path

from langchain_core.messages import HumanMessage
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from utils.llm_factory import create_llm
from utils.prompt_loader import load_prompt
from utils.svg_utils import convert_svg_to_png
from tools.tool_wrapper import standardize_tool_response, with_retry


class AnalyzeSVGInput(BaseModel):
    svg_file_path: str = Field(
        description="Path to the SVG file to analyze (e.g. the full_svg_path returned by execute_matplotlib_code)."
    )


@with_retry(max_attempts=2, delay=1.0)
def _analyze_svg(svg_content: str) -> dict:
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        tmp_path = tmp.name
    try:
        png_path = convert_svg_to_png(svg_content, tmp_path, scale=2.0)
        with open(png_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')

        llm = create_llm("vision", max_tokens=1000, temperature=0.3)
        prompt = load_prompt("tools/analyze_svg_with_vision.jinja")
        message = HumanMessage(content=[
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_data}"}},
        ])

        text = llm.invoke([message]).content
        if isinstance(text, list):
            text = " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in text)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"visual_quality": {"raw_feedback": text}, "overall_score": 7}
    finally:
        Path(tmp_path).unlink(missing_ok=True)


@standardize_tool_response
def _analyze_svg_file(svg_file_path: str):
    p = Path(svg_file_path)
    if not p.exists():
        raise ValueError(f"SVG file not found: {svg_file_path}")
    return _analyze_svg(p.read_text())


analyze_svg_with_vision = StructuredTool.from_function(
    func=_analyze_svg_file,
    name="analyze_svg_with_vision",
    description=(
        "Analyze an SVG file visually using a vision model. "
        "Pass the full_svg_path from execute_matplotlib_code to see what the chart actually looks like. "
        "Returns feedback on visual quality, alignment issues, and suggestions. "
        "Use this to verify your matplotlib output before finalizing. "
        "Do not use more than 3 times — after the third review, submit the best version regardless of remaining issues."
    ),
    args_schema=AnalyzeSVGInput,
)
