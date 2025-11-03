"""GPT-5 (or GPT-4-vision) final infographic image generation."""

import base64
import requests
from pathlib import Path
from utils.config_loader import ConfigLoader


def generate_final_image(composition_prompt: str, base_svg: str, subagent_svgs: dict, query: str) -> str:
    config = ConfigLoader()
    api_key = config.get("api", "openai_api_key")
    
    if not api_key or api_key.startswith("your_"):
        raise ValueError("OpenAI API key is required but not configured")
    
    model = config.get("models", "final_generation")
    
    url = "https://api.openai.com/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    full_prompt = f"""{composition_prompt}

Base SVG Template:
{base_svg}

Subagent SVG Elements:
{subagent_svgs}

Generate a final infographic image that composes all these elements."""
    
    body = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are an expert infographic designer."
            },
            {
                "role": "user",
                "content": full_prompt
            }
        ],
        "max_tokens": 4096,
        "temperature": 0.3
    }
    
    response = requests.post(url, headers=headers, json=body)
    
    if response.status_code != 200:
        raise Exception(f"OpenAI API error: {response.status_code} - {response.text}")
    
    data = response.json()
    
    final_content = data["choices"][0]["message"]["content"]
    
    output_dir = Path("outputs/final")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    safe_query = "".join(c for c in query if c.isalnum() or c in (' ', '-', '_')).rstrip()
    filename = f"infographic_{safe_query[:30].replace(' ', '_')}_final.txt"
    filepath = output_dir / filename
    
    with open(filepath, "w") as f:
        f.write(final_content)
    
    return str(filepath)


def create_gpt5_generation_node():
    def gpt5_node(state):
        composition_prompt = state.get("gpt5_prompt", "")
        base_svg = state.get("svg_draft", "")
        subagent_svgs = state.get("subagent_results", {})
        query = state.get("query", "")
        
        final_path = generate_final_image(composition_prompt, base_svg, subagent_svgs, query)
        
        state["final_image_path"] = final_path
        print(f"✓ GPT-5 generated final image")
        
        return state
    
    return gpt5_node
