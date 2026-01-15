from utils.llm_factory import create_llm
from utils.config_loader import ConfigLoader
from utils.prompt_loader import PromptLoader
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field
import base64
from pathlib import Path
from shutil import copy2
import json


class JudgeEvaluation(BaseModel):
    composition: int = Field(ge=1, le=5)
    clarity: int = Field(ge=1, le=5)
    visual_appeal: int = Field(ge=1, le=5)
    data_presentation: int = Field(ge=1, le=5)
    creativity: int = Field(ge=1, le=5)
    reasoning: str


def judge(state):
    config = ConfigLoader()
    
    query = state.get("query", "")
    candidate_paths = state.get("candidate_paths", [])
    output_dir = state.get("output_dir", "outputs/current")
    
    if not candidate_paths:
        raise ValueError("No candidate infographics to judge")
    
    evaluation_result = evaluate_infographics(query, candidate_paths, config)
    
    best_indices = evaluation_result["best_indices"]
    
    output_path = Path(output_dir)
    selected_dir = output_path / "selected"
    selected_dir.mkdir(parents=True, exist_ok=True)
    
    selected_paths = []
    for idx in best_indices:
        candidate_path = candidate_paths[idx]
        if len(best_indices) == 1:
            selected_path = selected_dir / "infographic.png"
        else:
            selected_path = selected_dir / f"infographic_{idx + 1}.png"
        
        copy2(candidate_path, selected_path)
        selected_paths.append(str(selected_path))
    
    scores_path = output_path / "scores.json"
    with open(scores_path, 'w') as f:
        json.dump(evaluation_result, f, indent=2)
    
    state["final_image_path"] = selected_paths[0]
    state["final_png_path"] = selected_paths[0]
    state["selected_paths"] = selected_paths
    state["judgment"] = evaluation_result
    state["needs_judgment"] = False
    
    return state


def evaluate_infographics(query: str, infographic_paths: list[str], config: ConfigLoader) -> dict:
    evaluations = []
    
    for idx, image_path in enumerate(infographic_paths):
        score = _evaluate_single_infographic(query, image_path, idx + 1, config)
        evaluations.append({
            "index": idx,
            "path": image_path,
            "score": score
        })
    
    max_score = max(evaluations, key=lambda x: x["score"]["total_score"])["score"]["total_score"]
    best_evaluations = [e for e in evaluations if e["score"]["total_score"] == max_score]
    
    return {
        "evaluations": evaluations,
        "best_indices": [e["index"] for e in best_evaluations],
        "best_paths": [e["path"] for e in best_evaluations],
        "best_score": best_evaluations[0]["score"],
        "is_tie": len(best_evaluations) > 1
    }


def _evaluate_single_infographic(query: str, image_path: str, number: int, config: ConfigLoader) -> dict:
    prompt_loader = PromptLoader()
    llm = create_llm(
        "judge",
        max_tokens=config.get("agents", "judge", "max_tokens", default=4096),
        temperature=config.get("agents", "judge", "temperature", default=0.1)
    )
    
    structured_llm = llm.with_structured_output(JudgeEvaluation)
    
    with open(image_path, "rb") as f:
        image_data = base64.b64encode(f.read()).decode("utf-8")
    
    prompt = prompt_loader.load("judge/main.jinja", query=query, number=number)
    
    message = HumanMessage(content=[
        {
            "type": "text",
            "text": prompt
        },
        {
            "type": "image_url",
            "image_url": {
                "url": f"data:image/png;base64,{image_data}",
                "detail": "high"
            }
        }
    ])
    
    evaluation = structured_llm.invoke([message])
    result = evaluation.model_dump()
    
    result["total_score"] = sum([
        result["composition"],
        result["clarity"],
        result["visual_appeal"],
        result["data_presentation"],
        result["creativity"]
    ])
    
    return result
