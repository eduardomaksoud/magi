import xml.etree.ElementTree as ET
from .svg_utils import validate_svg, extract_svg_dimensions

def merge_svgs(base_svg: str, elements: list[dict]) -> str:
    if not validate_svg(base_svg):
        raise ValueError("Invalid base SVG")
    
    base_root = ET.fromstring(base_svg)
    base_width, base_height = extract_svg_dimensions(base_svg)
    
    merged_elements = []
    
    # Extract existing elements from base
    for child in base_root:
        merged_elements.append(ET.tostring(child, encoding='unicode'))
    
    # Add new elements
    for element in elements:
        if 'svg' not in element or not element['svg']:
            continue
        
        svg_content = element['svg']
        x = element.get('x', 0)
        y = element.get('y', 0)
        
        if not validate_svg(svg_content):
            continue
        
        try:
            elem_root = ET.fromstring(svg_content)
            elem_width, elem_height = extract_svg_dimensions(svg_content)
            
            # Create a group with transform
            group_elem = ET.Element('g')
            group_elem.set('transform', f'translate({x}, {y})')
            
            # Copy all child elements from the SVG
            for child in elem_root:
                group_elem.append(child)
            
            merged_elements.append(ET.tostring(group_elem, encoding='unicode'))
            
        except Exception:
            continue
    
    # Build final SVG
    final_svg = f'''<svg width="{base_width}" height="{base_height}" 
                         xmlns="http://www.w3.org/2000/svg">
{''.join(merged_elements)}
</svg>'''
    
    return final_svg
