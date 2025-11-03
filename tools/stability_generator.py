import os
import requests
import base64
from pathlib import Path
from typing import Optional
from utils.config_loader import ConfigLoader
from agents.style_interpreter import interpret_style_from_query, generate_style_prompt, generate_negative_prompt

def generate_base_image(query: str) -> Optional[str]:
    config = ConfigLoader()
    api_key = config.get("api", "stability_api_key")
    
    if not api_key or api_key == "your_stability_api_key_here":
        raise ValueError("Stability API key not configured")
    
    width = config.get("stability", "width")
    height = config.get("stability", "height")
    
    # Analyze query for style preferences
    style_prefs = interpret_style_from_query(query)
    
    # Build prompt based on query intent - no hardcoded assumptions
    prompt = generate_style_prompt(query, style_prefs)
    
    url = "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    # Build request body
    text_prompts = [
        {
            "text": prompt,
            "weight": 1
        }
    ]
    
    # Add negative prompt only if query implies restrictions
    negative_prompt = generate_negative_prompt(style_prefs)
    if negative_prompt:
        text_prompts.append({
            "text": negative_prompt,
            "weight": -1
        })
    
    body = {
        "text_prompts": text_prompts,
        "cfg_scale": config.get("stability", "cfg_scale"),
        "width": width,
        "height": height,
        "samples": 1,
        "steps": config.get("stability", "steps")
    }
    
    response = requests.post(url, headers=headers, json=body)
    
    if response.status_code != 200:
        raise Exception(f"Stability API error: {response.status_code} - {response.text}")
    
    data = response.json()
    
    output_dir = Path("outputs/base_images")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    for i, image in enumerate(data["artifacts"]):
        if image["finishReason"] == "SUCCESS":
            image_data = base64.b64decode(image["base64"])
            
            safe_query = "".join(c for c in query if c.isalnum() or c in (' ', '-', '_')).rstrip()
            filename = f"{safe_query[:50]}_{i}.png"
            filepath = output_dir / filename
            
            with open(filepath, "wb") as f:
                f.write(image_data)
            
            return str(filepath)
    
    raise Exception("Failed to generate image")

def create_stability_node():
    def stability_node(state):
        state["base_image_path"] = generate_base_image(state["query"])
        return state
    
    return stability_node
