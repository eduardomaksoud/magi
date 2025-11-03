"""Extract and parse JSON from LLM responses."""

import json
import re


def extract_json(response_content: str) -> dict:
    """
    Extract JSON from LLM response, handling markdown code blocks.
    Raises JSONDecodeError if no valid JSON found.
    """
    content = response_content.strip()
    
    json_block_pattern = r'```(?:json)?\s*\n?(.*?)\n?```'
    match = re.search(json_block_pattern, content, re.DOTALL)
    
    if match:
        json_str = match.group(1).strip()
        return json.loads(json_str)
    
    return json.loads(content)

