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
    base_image_path: str | None
    svg_draft: str | None
    visualization_tasks: list[dict] | None
    subagent_results: Annotated[dict[str, str] | None, merge_dicts]
    refinement_round: int
    refinement_feedback: Annotated[dict[str, str] | None, merge_dicts]
    needs_refinement: bool
    final_svg: str | None
    final_svg_path: str | None
    visual_consistency_scores: dict[str, float] | None
    style_guidelines: dict | None  # Extracted from SVG, not hardcoded
    cross_element_feedback: dict[str, dict] | None  # Comparisons between elements
    sources: Annotated[list[dict] | None, add]  # Citations from all subagents
    quality_score: float | None
    quality_warnings: list[str] | None
    svg_viability_score: dict | None  # Binary/ternary evaluation results
    svg_viability_issues: list[str] | None
    needs_svg_simplification: bool
    final_quality_verdict: str | None  # Final SVG evaluation verdict
    final_quality_issues: list[str] | None  # Critical issues found in final SVG
