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
    output_dir: str | None
    style_specification: dict | None
    svg_draft: str | None
    visualization_tasks: list[dict] | None
    subagent_results: Annotated[dict[str, str] | None, merge_dicts]
    subagent_metadata: Annotated[dict[str, dict] | None, merge_dicts]
    style_guidelines: dict | None
    sources: Annotated[list[dict] | None, add]
    gpt5_prompt: str | None
    final_image_path: str | None
