import base64
import io
import tempfile
from pathlib import Path
from langchain_core.tools import Tool
from openai import OpenAI
from utils.config_loader import ConfigLoader
from utils.svg_utils import convert_svg_to_png
from utils.prompt_loader import PromptLoader
from tools.tool_wrapper import standardize_tool_response, with_retry


@standardize_tool_response
@with_retry(max_attempts=2, delay=1.0)
def analyze_svg_quality(svg_content: str):
    config = ConfigLoader()
    prompt_loader = PromptLoader()
    api_key = config.get("api", "openai_api_key")
    
    if not api_key or api_key.startswith("sk-proj-YOUR"):
        raise ValueError(
            "OpenAI API key is required but not configured. "
            "Please set 'openai_api_key' in config.toml under [api] section."
        )
    
    # Convert SVG to PNG in a temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.png', delete=False) as tmp_file:
        tmp_path = tmp_file.name
    
    try:
        # Convert SVG to PNG
        png_path = convert_svg_to_png(svg_content, tmp_path, scale=2.0)
        
        # Read PNG and encode to base64
        with open(png_path, 'rb') as img_file:
            image_data = base64.b64encode(img_file.read()).decode('utf-8')
        
        # Call OpenAI Vision API
        client = OpenAI(api_key=api_key)
        prompt_text = prompt_loader.load("tools/analyze_svg_with_vision.jinja")
        
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": prompt_text
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_data}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=1000,
            temperature=0.3
        )
        
        # Extract and return the response
        analysis_text = response.choices[0].message.content
        
        # Try to parse as JSON, otherwise return as text
        import json
        try:
            analysis = json.loads(analysis_text)
            return analysis
        except json.JSONDecodeError:
            # If not valid JSON, return structured format anyway
            return {
                "alignment_issues": [],
                "visual_quality": {"raw_feedback": analysis_text},
                "suggestions": [],
                "overall_score": 7,
                "strengths": []
            }
    
    finally:
        # Clean up temporary file
        Path(tmp_path).unlink(missing_ok=True)


analyze_svg_with_vision = Tool(
    name="analyze_svg_with_vision",
    description="Use twice. Analyze SVG visual quality using GPT-4 Vision. Returns detailed feedback on alignment, colors, typography, layout, and actionable suggestions for improvement.",
    func=lambda svg: analyze_svg_quality(svg)
)

