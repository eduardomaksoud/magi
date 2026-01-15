from utils.svg_utils import convert_svg_to_png
from utils.config_loader import ConfigLoader
from utils.prompt_loader import PromptLoader
from pathlib import Path
import base64
from openai import OpenAI
import requests
import json


def synthesize(state):
    config = ConfigLoader()
    prompt_loader = PromptLoader()
    api_key = config.get_api_key("openai")
    
    query = state.get("query", "")
    subagent_results = state.get("subagent_results", {})
    output_dir = state.get("output_dir", "outputs/current")
    integration_plan = state.get("integration_plan", "Compose elements into a cohesive infographic")
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    component_files = []
    component_descriptions = []
    
    tasks_by_id = {task['id']: task for task in state.get('visualization_tasks', [])}
    
    for task_id, svg_content in subagent_results.items():
        if not svg_content or not svg_content.strip():
            continue
        
        svg_dir = output_path / "elements" / "svg"
        svg_dir.mkdir(parents=True, exist_ok=True)
        svg_path = svg_dir / f"{task_id}.svg"
        
        with open(svg_path, 'w') as f:
            f.write(svg_content)
        
        png_dir = output_path / "elements" / "png"
        png_dir.mkdir(parents=True, exist_ok=True)
        png_path = png_dir / f"{task_id}.png"
        
        try:
            convert_svg_to_png(svg_content, str(png_path), scale=2.0)
            
            with open(png_path, "rb") as f:
                file_data = f.read()
                image_index = len(component_files)
                component_files.append((png_path, file_data))
            
            task = tasks_by_id.get(task_id, {})
            task_type = task.get('type', 'element')
            desc = task.get('content_description', task_id)
            component_descriptions.append(f"IMAGE {image_index}: [{task_type.upper()}] {task_id}\n{desc}")
            
        except Exception:
            pass
    
    if not component_files:
        raise ValueError("No valid components to synthesize")
    
    components_text = "\n\n".join(component_descriptions)
    prompt = prompt_loader.load("synthesizer/main.jinja", 
                                     query=query,
                                     integration_plan=integration_plan,
                                     components_text=components_text)

    try:
        n_variations = config.get("agents", "synthesizer", "image_count", default=3)
        
        headers = {
            'Authorization': f'Bearer {api_key}'
        }
        
        files = []
        for i, (path, data) in enumerate(component_files):
            files.append((f'image[{i}]', (path.name, data, 'image/png')))
        
        data = {
            'prompt': prompt,
            'model': config.get("agents", "synthesizer", "image_model", default="gpt-image-1"),
            'n': config.get("agents", "synthesizer", "image_count", default=3),
            'size': config.get("agents", "synthesizer", "image_size", default="auto"),
            'quality': config.get("agents", "synthesizer", "image_quality", default="high"),
            'background': config.get("agents", "synthesizer", "background", default="auto"),
            'input_fidelity': config.get("agents", "synthesizer", "input_fidelity", default="high")
        }
        
        response = requests.post(
            'https://api.openai.com/v1/images/edits',
            headers=headers,
            files=files,
            data=data
        )
        
        if response.status_code != 200:
            raise Exception(f"API returned {response.status_code}: {response.text}")
        
        result = response.json()
        candidate_paths = []
        
        candidates_dir = output_path / "candidates"
        candidates_dir.mkdir(parents=True, exist_ok=True)
        
        for idx, img_data in enumerate(result['data']):
            if 'b64_json' in img_data:
                image_data = base64.b64decode(img_data['b64_json'])
            elif 'url' in img_data:
                image_response = requests.get(img_data['url'])
                if image_response.status_code == 200:
                    image_data = image_response.content
                else:
                    raise Exception(f"Failed to download image: {image_response.status_code}")
            else:
                raise Exception("Unexpected response format from image API")
            
            candidate_path = candidates_dir / f"candidate_{idx + 1}.png"
            with open(candidate_path, 'wb') as f:
                f.write(image_data)
            candidate_paths.append(str(candidate_path))
        
        state["candidate_paths"] = candidate_paths
        state["needs_judgment"] = True
            
    except Exception as e:
        raise
    
    return state
