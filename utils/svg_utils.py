import html
import json
import re
from pathlib import Path

import cairosvg


def resolve_matplotlib_refs(svg_content):
    def replace_marker(match):
        p = Path(match.group(1).strip())
        if not p.exists():
            return match.group(0)
        full_svg = p.read_text()
        try:
            chart_svg = extract_svg(full_svg)
        except ValueError:
            chart_svg = full_svg
        chart_svg = re.sub(r'(width="[^"]+?)pt"', r'\1"', chart_svg)
        chart_svg = re.sub(r'(height="[^"]+?)pt"', r'\1"', chart_svg)
        return chart_svg
    return re.sub(r'<!--\s*MATPLOTLIB:\s*(.+?)\s*-->', replace_marker, svg_content)


def normalize_message_content(message):
    if hasattr(message, 'content'):
        content = message.content
        if isinstance(content, list):
            return ' '.join(str(item) for item in content)
        return str(content)
    return str(message)


def extract_svg(content):
    svg_start = content.find('<svg')
    svg_end = content.rfind('</svg>') + 6
    if svg_start != -1 and svg_end > svg_start:
        return content[svg_start:svg_end]

    svg_patterns = [
        r'```svg\s*\n(.*?)\n```',
        r'```xml\s*\n(.*?)\n```',
        r'```\s*\n(<svg.*?</svg>)',
        r'```(?:svg|xml)?\s*(<?svg.*?</svg>)```',
        r'```(?:svg|xml)?\s*\n(<svg[\s\S]*?</svg>)\s*```',
    ]
    for pattern in svg_patterns:
        match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
        if match:
            inner = match.group(1).strip()
            if '<svg' in inner.lower():
                start = inner.lower().find('<svg')
                end = inner.lower().rfind('</svg>') + 6
                if start != -1 and end > start:
                    return inner[start:end]

    try:
        data = json.loads(content)
        if isinstance(data, dict) and data.get('svg'):
            return data['svg']
    except (json.JSONDecodeError, ValueError):
        pass

    raise ValueError("Could not extract SVG from content")


def has_svg_content(response):
    if hasattr(response, 'content'):
        content = response.content
        if isinstance(content, str):
            return '<svg' in content.lower()
    return False


def get_svg_from_last_ai_message(messages):
    for msg in reversed(messages):
        if type(msg).__name__ != 'AIMessage':
            continue
        content = normalize_message_content(msg)
        if '<svg' in content.lower():
            try:
                return extract_svg(content)
            except ValueError:
                pass
        markers = re.findall(r'<!--\s*MATPLOTLIB:\s*(.+?)\s*-->', content)
        if markers:
            p = Path(markers[-1].strip())
            if p.exists():
                file_content = p.read_text()
                try:
                    return extract_svg(file_content)
                except ValueError:
                    return file_content
    return None


def escape_svg_content(svg_content):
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
    return re.sub(r'(<text[^>]*>)(.*?)(</text>)', escape_text_content, svg_content, flags=re.DOTALL)


def inline_css_variables(svg_content):
    variables = {}
    for block in re.finditer(r':root\s*\{([^}]*)\}', svg_content):
        for decl in re.finditer(r'--([\w-]+)\s*:\s*([^;]+?)\s*(?:;|$)', block.group(1)):
            variables[decl.group(1)] = decl.group(2).strip()

    if not variables:
        return svg_content

    def resolve(name, fallback):
        seen = set()
        value = variables.get(name)
        while value is not None:
            inner = re.fullmatch(r'var\(\s*--([\w-]+)\s*(?:,\s*([^)]+))?\)', value.strip())
            if not inner:
                return value
            next_name = inner.group(1)
            if next_name in seen:
                return inner.group(2).strip() if inner.group(2) else fallback
            seen.add(next_name)
            value = variables.get(next_name)
            if value is None and inner.group(2):
                return inner.group(2).strip()
        return fallback

    def replace_var(match):
        name = match.group(1)
        fallback = match.group(2).strip() if match.group(2) else None
        resolved = resolve(name, fallback)
        return resolved if resolved is not None else match.group(0)

    svg_content = re.sub(r'var\(\s*--([\w-]+)\s*(?:,\s*([^)]+))?\)', replace_var, svg_content)
    svg_content = re.sub(r':root\s*\{[^}]*\}', '', svg_content)
    return svg_content


def convert_svg_to_png(svg_content, output_path, scale=2.0):
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    svg_content = inline_css_variables(svg_content)
    svg_content = escape_svg_content(svg_content)
    cairosvg.svg2png(
        bytestring=svg_content.encode('utf-8'),
        write_to=str(output_file),
        scale=scale,
    )
    return str(output_file)
