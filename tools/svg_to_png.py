"""Convert SVG files to PNG for multimodal vision input."""

import cairosvg
import html
from pathlib import Path


def clean_svg(svg_content: str) -> str:
    """Clean and escape SVG content to ensure valid XML."""
    # Basic cleanup: escape unescaped ampersands
    svg_content = svg_content.replace(' & ', ' &amp; ')
    # Fix common issues
    svg_content = svg_content.replace('< ', '&lt; ')
    svg_content = svg_content.replace(' >', ' &gt;')
    return svg_content


def svg_to_png(svg_content: str, output_path: str, width: int = 800, height: int = 600) -> str:
    """
    Convert SVG content to PNG file.
    
    Args:
        svg_content: SVG string content
        output_path: Path where PNG should be saved
        width: Output width in pixels
        height: Output height in pixels
    
    Returns:
        Path to saved PNG file or None if conversion failed
    """
    try:
        cleaned_svg = clean_svg(svg_content)
        cairosvg.svg2png(
            bytestring=cleaned_svg.encode('utf-8'),
            write_to=output_path,
            output_width=width,
            output_height=height
        )
        return str(output_path)
    except Exception as e:
        print(f"  ⚠️  Failed to render SVG: {str(e)[:100]}")
        return None


def render_all_svgs_to_png(base_svg: str, subagent_svgs: dict, output_dir: str) -> dict:
    """
    Render base SVG and all subagent SVGs to PNG files.
    
    Returns:
        Dict mapping {element_id: png_path}
    """
    output_path = Path(output_dir)
    elements_dir = output_path / "elements_png"
    elements_dir.mkdir(parents=True, exist_ok=True)
    
    rendered_pngs = {}
    
    # Render base template
    base_png_path = output_path / "base_template.png"
    result = svg_to_png(base_svg, str(base_png_path), width=1024, height=1536)
    if result:
        rendered_pngs["base"] = result
    
    # Render each subagent SVG
    for element_id, svg_content in subagent_svgs.items():
        png_path = elements_dir / f"{element_id}.png"
        result = svg_to_png(svg_content, str(png_path), width=400, height=300)
        if result:
            rendered_pngs[element_id] = result
    
    print(f"  ✓ Successfully rendered {len(rendered_pngs)} images")
    return rendered_pngs

