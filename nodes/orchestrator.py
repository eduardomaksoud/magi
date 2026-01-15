from langchain_core.messages import HumanMessage
from pydantic import BaseModel
from utils.llm_factory import create_llm
from utils.config_loader import ConfigLoader
from utils.prompt_loader import PromptLoader
import os


class StyleSpecification(BaseModel):
    visual_style: str
    color_palette: list[str]
    layout_type: str


class VisualizationTask(BaseModel):
    id: str
    type: str
    data_requirements: str
    content_description: str


class OrchestratorPlan(BaseModel):
    overall_description: str
    style_specification: StyleSpecification
    visualization_tasks: list[VisualizationTask]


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
    
    visualization_tasks = [task.model_dump() for task in plan_data.visualization_tasks]
    style_spec = plan_data.style_specification.model_dump()
    overall_description = plan_data.overall_description
    
    
    for task in visualization_tasks:
        task["style_guidelines"] = style_spec
    
    state["visualization_tasks"] = visualization_tasks
    state["style_specification"] = style_spec
    state["overall_infographic_description"] = overall_description
    state["subagent_results"] = {}
    
    return state