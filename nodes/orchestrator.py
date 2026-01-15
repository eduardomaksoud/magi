from langchain_core.messages import HumanMessage
from pydantic import BaseModel
from utils.llm_factory import create_llm
from utils.config_loader import ConfigLoader
from utils.prompt_loader import PromptLoader
import os


class VisualizationTask(BaseModel):
    id: str
    description: str


class OrchestratorPlan(BaseModel):
    tasks: list[VisualizationTask]
    integration_plan: str


def plan(state):
    query = state["query"]
    output_dir = state.get("output_dir", "outputs/current")
    
    os.environ['INFOGRAPHIC_OUTPUT_DIR'] = output_dir
    
    config = ConfigLoader()
    prompt_loader = PromptLoader()
    llm = create_llm("orchestrator", 
                     max_tokens=config.get("agents", "orchestrator", "max_tokens", default=8192),
                     temperature=config.get("agents", "orchestrator", "temperature", default=0.2))
    
    structured_llm = llm.with_structured_output(OrchestratorPlan)
    
    plan_prompt = prompt_loader.load(
        "orchestrator/main.jinja", 
        query=query
    )
    
    plan_data = structured_llm.invoke([HumanMessage(content=plan_prompt)])
    
    tasks = [task.model_dump() for task in plan_data.tasks]
    integration_plan = plan_data.integration_plan
    
    state["visualization_tasks"] = tasks
    state["integration_plan"] = integration_plan
    state["subagent_results"] = {}
    
    return state