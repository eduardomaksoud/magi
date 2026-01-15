import re
import json
import cairosvg
import html
from pathlib import Path


def normalize_message_content(message):
    if hasattr(message, 'content'):
        content = message.content
        if isinstance(content, list):
            return ' '.join(str(item) for item in content)
        return str(content)
    return str(message)


def extract_svg_from_messages(messages, svg_extractor):
    for message in reversed(messages):
        content = normalize_message_content(message)
        if '<svg' in content.lower():
            try:
                return svg_extractor.extract(content)
            except ValueError:
                continue
    return None


class SVGExtractor:
    @staticmethod
    def extract(content: str) -> str:
        svg_start = content.find('<svg')
        svg_end = content.rfind('</svg>') + 6
        
        if svg_start != -1 and svg_end > svg_start:
            return content[svg_start:svg_end]
        
        svg_patterns = [
            r'```svg\s*\n(.*?)\n```',
            r'```xml\s*\n(.*?)\n```', 
            r'```\s*\n(<svg.*?</svg>)',
            r'```(?:svg|xml)?\s*(<?svg.*?</svg>)```',
            r'```(?:svg|xml)?\s*\n(<svg[\s\S]*?</svg>)\s*```'
        ]
        
        for pattern in svg_patterns:
            svg_match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
            if svg_match:
                svg_content = svg_match.group(1).strip()
                if '<svg' in svg_content.lower():
                    inner_start = svg_content.lower().find('<svg')
                    inner_end = svg_content.lower().rfind('</svg>') + 6
                    if inner_start != -1 and inner_end > inner_start:
                        return svg_content[inner_start:inner_end]
        
        try:
            data = json.loads(content)
            if isinstance(data, dict) and 'svg' in data and data['svg']:
                return data['svg']
        except (json.JSONDecodeError, ValueError):
            pass
        
        raise ValueError("Could not extract SVG from LLM response")
    
    @staticmethod
    def has_svg_content(response) -> bool:
        if hasattr(response, 'content'):
            content = response.content
            if isinstance(content, str):
                return '<svg' in content.lower()
        return False


def escape_svg_content(svg_content: str) -> str:
    def escape_text_content(match):
        opening_tag = match.group(1)
        text_content = match.group(2)
        closing_tag = match.group(3)
        
        escaped_content = []
        for char in text_content:
            code_point = ord(char)
            if code_point > 127 or char in ['<', '>', '&']:
                if char == '&' and not re.match(r'&[a-zA-Z0-9]+;', text_content[len(escaped_content):]):
                    escaped_content.append(f'&#{code_point};')
                elif char not in ['<', '>']:
                    escaped_content.append(f'&#{code_point};')
                else:
                    escaped_content.append(html.escape(char))
            else:
                escaped_content.append(char)
        
        return opening_tag + ''.join(escaped_content) + closing_tag
    
    pattern = r'(<text[^>]*>)(.*?)(</text>)'
    svg_content = re.sub(pattern, escape_text_content, svg_content, flags=re.DOTALL)
    
    return svg_content


def convert_svg_to_png(svg_content: str, output_path: str, scale: float = 2.0) -> str:
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    svg_content = escape_svg_content(svg_content)
    
    cairosvg.svg2png(
        bytestring=svg_content.encode('utf-8'),
        write_to=str(output_file),
        scale=scale
    )
    
    return str(output_file)

