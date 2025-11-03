import xml.etree.ElementTree as ET

def validate_svg(svg_string: str) -> bool:
    try:
        root = ET.fromstring(svg_string)
        return root.tag.endswith('svg') or root.tag == 'svg'
    except ET.ParseError:
        return False

def extract_svg_dimensions(svg_string: str) -> tuple[int, int]:
    try:
        root = ET.fromstring(svg_string)
        width = root.get('width', '100').replace('px', '')
        height = root.get('height', '100').replace('px', '')
        
        if not width.isdigit():
            viewbox = root.get('viewBox', '0 0 100 100').split()
            width = viewbox[2] if len(viewbox) >= 4 else '100'
        
        if not height.isdigit():
            viewbox = root.get('viewBox', '0 0 100 100').split()
            height = viewbox[3] if len(viewbox) >= 4 else '100'
        
        return (int(width), int(height))
    except:
        return (100, 100)

def create_svg_text(text: str, x: int, y: int, font_size: int = 16, 
                   font_family: str = "Arial", color: str = "#333333", 
                   font_weight: str = "normal") -> str:
    return f'''<text x="{x}" y="{y}" font-family="{font_family}" 
                     font-size="{font_size}" fill="{color}" 
                     font-weight="{font_weight}">{text}</text>'''

def create_svg_rect(x: int, y: int, width: int, height: int, 
                   fill: str = "none", stroke: str = "#333333", 
                   stroke_width: int = 2, rx: int = 0) -> str:
    return f'''<rect x="{x}" y="{y}" width="{width}" height="{height}" 
                     fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}" 
                     rx="{rx}"/>'''

def wrap_svg_elements(elements: list[str], width: int, height: int) -> str:
    svg_content = '\n'.join(elements)
    return f'''<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">
{svg_content}
</svg>'''
