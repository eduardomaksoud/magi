import base64
import io
from pathlib import Path

import requests

from utils.config_loader import ConfigLoader
from utils.prompt_loader import load_prompt


def synthesize(state):
    config = ConfigLoader()
    query = state.get("query", "")
    subagent_results = state.get("subagent_results", {})
    output_dir = state.get("output_dir", "outputs/current")
    plan_description = state.get("plan_description", "Compose elements into a cohesive infographic")

    tasks_by_id = {task['id']: task for task in state.get('visualization_tasks', [])}
    component_files = []
    component_descriptions = []

    for task_id, svg_content in subagent_results.items():
        if not svg_content or not svg_content.strip():
            continue
        png_path = Path(output_dir) / "elements" / "png" / f"{task_id}.png"
        if not png_path.exists():
            continue
        component_files.append((png_path, png_path.read_bytes()))
        desc = tasks_by_id.get(task_id, {}).get('description', task_id)
        component_descriptions.append(f"IMAGE {len(component_files) - 1}: {task_id}\n{desc}")

    if not component_files:
        raise ValueError("No valid components to synthesize")

    prompt = load_prompt(
        "synthesizer/main.jinja",
        query=query,
        plan_description=plan_description,
        components_text="\n\n".join(component_descriptions),
    )

    image_model = config.get("agents", "synthesizer", "image_model", default="gpt-image-1.5")
    if "gemini" in image_model:
        candidate_images, synth_usage = _synthesize_google(prompt, component_files, config)
    else:
        candidate_images, synth_usage = _synthesize_openai(prompt, component_files, config)

    candidates_dir = Path(output_dir) / "candidates"
    candidates_dir.mkdir(parents=True, exist_ok=True)
    candidate_paths = []
    for idx, image_data in enumerate(candidate_images):
        path = candidates_dir / f"candidate_{idx + 1}.png"
        path.write_bytes(image_data)
        candidate_paths.append(str(path))

    return {"candidate_paths": candidate_paths, "synthesizer_usage": synth_usage}


def _synthesize_openai(prompt, component_files, config):
    api_key = config.get_api_key("openai")
    files = [(f'image[{i}]', (path.name, data, 'image/png')) for i, (path, data) in enumerate(component_files)]
    data = {
        'prompt': prompt,
        'model': config.get("agents", "synthesizer", "image_model", default="gpt-image-1.5"),
        'n': config.get("agents", "synthesizer", "image_count", default=3),
        'size': config.get("agents", "synthesizer", "image_size", default="auto"),
        'quality': config.get("agents", "synthesizer", "image_quality", default="high"),
        'background': config.get("agents", "synthesizer", "background", default="auto"),
        'input_fidelity': config.get("agents", "synthesizer", "input_fidelity", default="high"),
    }
    response = requests.post(
        'https://api.openai.com/v1/images/edits',
        headers={'Authorization': f'Bearer {api_key}'},
        files=files,
        data=data,
    )
    if response.status_code != 200:
        raise Exception(f"OpenAI API returned {response.status_code}: {response.text}")

    candidates = []
    for img in response.json()['data']:
        if 'b64_json' in img:
            candidates.append(base64.b64decode(img['b64_json']))
        elif 'url' in img:
            r = requests.get(img['url'])
            if r.status_code == 200:
                candidates.append(r.content)
            else:
                raise Exception(f"Failed to download image: {r.status_code}")
        else:
            raise Exception("Unexpected response format from OpenAI image API")

    return candidates, response.json().get("usage", {})


def _synthesize_google(prompt, component_files, config):
    from google import genai
    from google.genai import types
    from PIL import Image

    client = genai.Client(api_key=config.get_api_key("google"))
    image_model = config.get("agents", "synthesizer", "image_model", default="gemini-2.0-flash-preview-image-generation")
    image_count = config.get("agents", "synthesizer", "image_count", default=3)

    parts = [prompt] + [Image.open(io.BytesIO(data)) for _, data in component_files]

    candidates = []
    total_input = 0
    total_output = 0
    for _ in range(image_count):
        response = client.models.generate_content(
            model=image_model,
            contents=parts,
            config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
        )
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            total_input += getattr(response.usage_metadata, "prompt_token_count", 0) or 0
            total_output += getattr(response.usage_metadata, "candidates_token_count", 0) or 0
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                candidates.append(part.inline_data.data)
                break

    return candidates, {"input_tokens": total_input, "output_tokens": total_output, "total_tokens": total_input + total_output}
