"""Image generation tool using OpenAI GPT Image."""

import base64
from openai import OpenAI
from utils.config_loader import ConfigLoader


def generate_infographic_image(prompt: str, query: str, output_dir: str = "outputs/current") -> str:
    """
    Generate final infographic image using OpenAI GPT Image.
    Returns path to saved PNG file.
    """
    config = ConfigLoader()
    api_key = config.get("api", "openai_api_key")
    
    if not api_key or api_key.startswith("your_"):
        raise ValueError("OpenAI API key is required but not configured")
    
    client = OpenAI(api_key=api_key)
    
    # Use DALL-E 3 which doesn't require organization verification
    response = client.images.generate(
        model="dall-e-3",
        prompt=prompt[:4000],  # DALL-E has 4000 char limit
        n=1,
        size="1024x1792",
        quality="standard",
        response_format="b64_json"
    )
    
    image_base64 = response.data[0].b64_json
    image_bytes = base64.b64decode(image_base64)
    
    from pathlib import Path
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    filepath = output_path / "final_infographic.png"
    
    with open(filepath, "wb") as f:
        f.write(image_bytes)
    
    return str(filepath)

