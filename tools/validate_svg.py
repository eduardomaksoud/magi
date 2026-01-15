from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field
from tools.tool_wrapper import standardize_tool_response
import xml.etree.ElementTree as ET
import re


class ValidateSVGInput(BaseModel):
    svg_code: str = Field(description="The complete SVG code string to validate, including <svg> tags")


@standardize_tool_response
def validate_svg_code(svg_code: str):
    errors = []
    warnings = []
    
    if not svg_code or not isinstance(svg_code, str):
        errors.append("SVG code is empty or not a string")
        return {"valid": False, "errors": errors, "warnings": warnings}
    
    svg_code = svg_code.strip()
    
    if not svg_code.startswith('<svg'):
        errors.append("SVG must start with <svg tag")
    
    if not svg_code.endswith('</svg>'):
        errors.append("SVG must end with </svg> closing tag")
    
    try:
        root = ET.fromstring(svg_code)
        
        if root.tag != '{http://www.w3.org/2000/svg}svg' and root.tag != 'svg':
            errors.append(f"Root element must be <svg>, found <{root.tag}>")
        
        xmlns = root.get('xmlns')
        if not xmlns or xmlns != 'http://www.w3.org/2000/svg':
            warnings.append("Missing or incorrect xmlns attribute. Should be 'http://www.w3.org/2000/svg'")
        
        width = root.get('width')
        height = root.get('height')
        viewBox = root.get('viewBox')
        
        if not viewBox and (not width or not height):
            warnings.append("SVG should have either viewBox or both width and height attributes for proper rendering")
        
        if viewBox:
            viewbox_parts = viewBox.split()
            if len(viewbox_parts) != 4:
                errors.append(f"viewBox should have 4 values (x y width height), found {len(viewbox_parts)}")
            else:
                try:
                    [float(v) for v in viewbox_parts]
                except ValueError:
                    errors.append("viewBox values must be numeric")
        
        if width:
            try:
                width_val = re.sub(r'[a-zA-Z%]', '', width)
                if width_val:
                    float(width_val)
            except ValueError:
                errors.append(f"Invalid width value: {width}")
        
        if height:
            try:
                height_val = re.sub(r'[a-zA-Z%]', '', height)
                if height_val:
                    float(height_val)
            except ValueError:
                errors.append(f"Invalid height value: {height}")
        
        text_elements = root.findall('.//{http://www.w3.org/2000/svg}text') + root.findall('.//text')
        if text_elements:
            for text_elem in text_elements:
                if text_elem.text and len(text_elem.text.strip()) == 0:
                    tspans = text_elem.findall('.//{http://www.w3.org/2000/svg}tspan') + text_elem.findall('.//tspan')
                    if not tspans:
                        warnings.append("Empty text element found - may not render as expected")
        
        style_elements = root.findall('.//{http://www.w3.org/2000/svg}style') + root.findall('.//style')
        if style_elements:
            for style in style_elements:
                if style.text and '<' in style.text:
                    errors.append("Style element contains unescaped '<' character")
        
    except ET.ParseError as e:
        errors.append(f"XML parsing error: {str(e)}")
        return {"valid": False, "errors": errors, "warnings": warnings}
    
    except Exception as e:
        errors.append(f"Unexpected error during validation: {str(e)}")
        return {"valid": False, "errors": errors, "warnings": warnings}
    
    is_valid = len(errors) == 0
    
    result = {
        "valid": is_valid,
        "errors": errors,
        "warnings": warnings
    }
    
    if is_valid and not warnings:
        result["message"] = "SVG is valid with no issues"
    elif is_valid and warnings:
        result["message"] = f"SVG is valid but has {len(warnings)} warning(s)"
    else:
        result["message"] = f"SVG is invalid with {len(errors)} error(s)"
    
    return result


validate_svg = StructuredTool.from_function(
    func=validate_svg_code,
    name="validate_svg",
    description="Validate SVG code for structural correctness, required attributes, and common issues. Returns validation results with specific errors and warnings. Use this to check your generated SVG before finalizing.",
    args_schema=ValidateSVGInput
)

