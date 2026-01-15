from typing import TypedDict, Annotated
from operator import add
from copy import deepcopy

def deep_merge_dicts(left: dict | None, right: dict | None) -> dict:
    if left is None:
        return deepcopy(right) if right else {}
    if right is None:
        return deepcopy(left)
    
    result = deepcopy(left)
    
    for key, value in right.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        else:
            result[key] = deepcopy(value)
    
    return result

class InfographicState(TypedDict):
    query: str
    output_dir: str | None
    overall_infographic_description: str | None
    style_specification: dict | None
    visualization_tasks: list[dict] | None
    subagent_results: Annotated[dict[str, str] | None, deep_merge_dicts]
    subagent_metadata: Annotated[dict[str, dict] | None, deep_merge_dicts]
    style_guidelines: dict | None
    sources: Annotated[list[dict] | None, add]
    candidate_paths: list[str] | None
    needs_judgment: bool | None
    judgment: dict | None
    final_image_path: str | None

def validate_state(state: InfographicState) -> tuple[bool, list[str]]:
    errors = []
    
    if not state.get("query"):
        errors.append("Query is required")
    
    if state.get("visualization_tasks") is not None:
        if not isinstance(state["visualization_tasks"], list):
            errors.append("visualization_tasks must be a list")
        else:
            for i, task in enumerate(state["visualization_tasks"]):
                if not isinstance(task, dict):
                    errors.append(f"visualization_tasks[{i}] must be a dictionary")
                elif not task.get("id"):
                    errors.append(f"visualization_tasks[{i}] missing required 'id' field")
    
    return len(errors) == 0, errors

def create_initial_state(query: str, output_dir: str) -> InfographicState:
    return InfographicState(
        query=query,
        output_dir=output_dir,
        overall_infographic_description=None,
        style_specification=None,
        visualization_tasks=None,
        subagent_results=None,
        subagent_metadata=None,
        style_guidelines=None,
        sources=[],
        candidate_paths=None,
        needs_judgment=None,
        judgment=None,
        final_image_path=None
    )
