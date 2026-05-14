from operator import add
from typing import Annotated, TypedDict


def merge_dicts(left: dict | None, right: dict | None) -> dict:
    return {**(left or {}), **(right or {})}


class InfographicState(TypedDict):
    query: str
    output_dir: str | None
    plan_description: str | None
    visualization_tasks: list[dict] | None
    subagent_results: Annotated[dict[str, str] | None, merge_dicts]
    subagent_metadata: Annotated[dict[str, dict] | None, merge_dicts]
    candidate_paths: list[str] | None
    synthesizer_usage: dict | None
    evaluations: Annotated[list[dict] | None, add]
    judge_usage: dict | None
    judgment: dict | None
    final_image_path: str | None


def create_initial_state(query: str, output_dir: str) -> InfographicState:
    return InfographicState(
        query=query,
        output_dir=output_dir,
        plan_description=None,
        visualization_tasks=None,
        subagent_results=None,
        subagent_metadata=None,
        candidate_paths=None,
        synthesizer_usage=None,
        evaluations=[],
        judge_usage=None,
        judgment=None,
        final_image_path=None,
    )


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
