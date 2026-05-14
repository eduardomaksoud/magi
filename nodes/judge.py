import base64
import json
from pathlib import Path
from shutil import copy2

from langchain_core.messages import HumanMessage
from pydantic import BaseModel, Field

from utils.config_loader import ConfigLoader
from utils.llm_factory import create_llm
from utils.prompt_loader import load_prompt


class CandidateScore(BaseModel):
    candidate_index: int = Field(ge=0)
    usefulness: int = Field(ge=1, le=5)
    legibility: int = Field(ge=1, le=5)
    design: int = Field(ge=1, le=5)
    aesthetics: int = Field(ge=1, le=5)
    reasoning: str


class ComparativeEvaluation(BaseModel):
    evaluations: list[CandidateScore]


def evaluate(state):
    query = state.get("query", "")
    candidate_paths = state.get("candidate_paths", [])
    if not candidate_paths:
        raise ValueError("No candidate_paths provided for evaluation")

    config = ConfigLoader()
    llm = create_llm(
        "judge",
        max_tokens=config.get("agents", "judge", "max_tokens", default=4096),
        temperature=config.get("agents", "judge", "temperature", default=0.1),
    )

    prompt = load_prompt("judge/main.jinja", query=query, num_candidates=len(candidate_paths))
    content = [{"type": "text", "text": prompt}]
    for idx, path in enumerate(candidate_paths):
        content.append({"type": "text", "text": f"\n--- CANDIDATE {idx + 1} ---"})
        image_b64 = base64.b64encode(open(path, "rb").read()).decode("utf-8")
        content.append({"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}", "detail": "high"}})

    raw_result = llm.with_structured_output(ComparativeEvaluation, include_raw=True).invoke([HumanMessage(content=content)])
    raw_message = raw_result["raw"]

    judge_usage = {}
    if hasattr(raw_message, "usage_metadata") and raw_message.usage_metadata:
        judge_usage = {
            "input_tokens": raw_message.usage_metadata.get("input_tokens", 0),
            "output_tokens": raw_message.usage_metadata.get("output_tokens", 0),
            "total_tokens": raw_message.usage_metadata.get("total_tokens", 0),
        }

    evaluations = []
    for ev in raw_result["parsed"].evaluations:
        r = ev.model_dump()
        idx = r["candidate_index"] - 1
        if idx < 0 or idx >= len(candidate_paths):
            continue
        evaluations.append({
            "index": idx,
            "path": candidate_paths[idx],
            "score": {
                "usefulness": r["usefulness"],
                "legibility": r["legibility"],
                "design": r["design"],
                "aesthetics": r["aesthetics"],
                "reasoning": r["reasoning"],
                "total_score": r["usefulness"] + r["legibility"] + r["design"] + r["aesthetics"],
            },
        })

    return {"evaluations": evaluations, "judge_usage": judge_usage}


def select(state):
    evaluations = sorted(state.get("evaluations", []), key=lambda x: x["index"])
    output_dir = state.get("output_dir", "outputs/current")
    if not evaluations:
        raise ValueError("No evaluations to select from")

    max_score = max(e["score"]["total_score"] for e in evaluations)
    best = [e for e in evaluations if e["score"]["total_score"] == max_score]

    selected_dir = Path(output_dir) / "selected"
    selected_dir.mkdir(parents=True, exist_ok=True)

    selected_paths = []
    for e in best:
        dest = selected_dir / ("infographic.png" if len(best) == 1 else f"infographic_{e['index'] + 1}.png")
        copy2(e["path"], dest)
        selected_paths.append(str(dest))

    judgment = {
        "evaluations": evaluations,
        "best_indices": [e["index"] for e in best],
        "best_paths": [e["path"] for e in best],
        "best_score": best[0]["score"],
        "is_tie": len(best) > 1,
    }

    with open(Path(output_dir) / "scores.json", 'w') as f:
        json.dump(judgment, f, indent=2)

    return {"final_image_path": selected_paths[0], "judgment": judgment}
