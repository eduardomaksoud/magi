from typing import TypedDict, Annotated
from operator import add

def merge_dicts(left: dict | None, right: dict | None) -> dict:
    if left is None:
        return right or {}
    if right is None:
        return left
    return {**left, **right}

class InfographicState(TypedDict):
    query: str
    style_specification: dict | None
    svg_draft: str | None
    visualization_tasks: list[dict] | None
    subagent_results: Annotated[dict[str, str] | None, merge_dicts]
    subagent_metadata: Annotated[dict[str, dict] | None, merge_dicts]
    refinement_round: int
    refinement_feedback: Annotated[dict[str, str] | None, merge_dicts]
    needs_refinement: bool
    style_guidelines: dict | None
    cross_element_feedback: dict[str, dict] | None
    sources: Annotated[list[dict] | None, add]
    visual_consistency_scores: dict[str, float] | None
    svg_viability_score: dict | None
    svg_viability_issues: list[str] | None
    needs_svg_simplification: bool
    quality_score: float | None
    quality_warnings: list[str] | None
    final_quality_verdict: str | None
    final_quality_issues: list[str] | None
    gpt5_prompt: str | None
    final_image_path: str | None
