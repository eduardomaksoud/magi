from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from utils.config_loader import ConfigLoader
from utils.llm_factory import create_llm
from utils.prompt_loader import load_prompt


class VisualizationTask(BaseModel):
    id: str
    description: str


class OrchestratorPlan(BaseModel):
    tasks: list[VisualizationTask]
    plan_description: str


def plan(state):
    query = state["query"]
    config = ConfigLoader()
    llm = create_llm(
        "orchestrator",
        max_tokens=config.get("agents", "orchestrator", "max_tokens", default=8192),
        temperature=config.get("agents", "orchestrator", "temperature", default=0.2),
    )
    structured_llm = llm.with_structured_output(OrchestratorPlan)
    max_elements = config.get("agents", "orchestrator", "max_elements", default=None)
    prompt = load_prompt("orchestrator/main.jinja", query=query, max_elements=max_elements)
    plan_data = structured_llm.invoke([HumanMessage(content=prompt)])
    return {
        "visualization_tasks": [task.model_dump() for task in plan_data.tasks],
        "plan_description": plan_data.plan_description,
        "subagent_results": {},
    }
