from langchain_core.messages import HumanMessage, ToolMessage
from langchain.agents import create_agent
from langgraph.errors import GraphRecursionError
from pydantic import BaseModel, Field
from utils.llm_factory import create_llm
from utils.prompt_loader import PromptLoader
from utils.svg_utils import SVGExtractor, extract_svg_from_messages
from utils.config_loader import ConfigLoader
from tools.search_web_for_factual_grounding import search_web_for_factual_grounding, set_current_task_id
from tools.execute_matplotlib_code_tool import execute_matplotlib_code_tool
from tools.get_icons_from_iconify_api import get_icons_from_iconify_api
from tools.validate_svg import validate_svg
from pathlib import Path


class SVGOutput(BaseModel):
    svg_code: str = Field(description="Complete SVG code including <svg> tags with xmlns, width, height attributes and all visual elements")


def execute(state):
    config = ConfigLoader()
    prompt_loader = PromptLoader()
    svg_extractor = SVGExtractor()
    
    task = state.get("task")
    if not task:
        return {}
    
    task_id = task.get("id", "unknown")
    max_retries = config.get("agents", "subagent", "max_retries", default=1)
    max_tokens = config.get("agents", "subagent", "max_tokens", default=64000)
    temperature = config.get("agents", "subagent", "temperature", default=0.3)
    max_iterations = config.get("agents", "subagent", "max_iterations", default=10)
    
    # Set the current task ID for source attribution
    set_current_task_id(task_id)
    
    tools = [
        # list_available_csv_files_from_local_directory,
        # load_csv_from_local_directory,
        search_web_for_factual_grounding,
        execute_matplotlib_code_tool,
        get_icons_from_iconify_api,
        validate_svg,
        # analyze_svg_with_vision,  # Disabled: causes recursion loops and adds cost
    ]
    
    for attempt in range(max_retries):
        messages = []
        llm = None
        try:
            llm = create_llm("subagent", max_tokens=max_tokens, temperature=temperature)
            agent = create_agent(model=llm, tools=tools)
            
            prompt = prompt_loader.load("subagent/main.jinja", task=task, query=state["query"])
            
            try:
                for chunk in agent.stream(
                    {"messages": [HumanMessage(content=prompt)]},
                    config={"recursion_limit": max_iterations}
                ):
                    if "messages" in chunk:
                        messages.extend(chunk["messages"])
            except GraphRecursionError as e:
                print(f"⚠️  Recursion limit hit for {task_id}, using gathered data to generate SVG...")
            
            svg_content = extract_svg_from_messages(messages, svg_extractor)
            
            if not svg_content and llm:
                svg_content = generate_svg_from_context(llm, messages, task)
            
            if not svg_content:
                raise ValueError("No SVG content generated")
            
            svg_dir = Path(state.get("output_dir", "outputs/current")) / "elements" / "svg"
            svg_dir.mkdir(parents=True, exist_ok=True)
            svg_path = svg_dir / f"{task_id}.svg"
            
            with open(svg_path, "w") as f:
                f.write(svg_content)
            
            return {
                "subagent_results": {task_id: svg_content},
                "subagent_metadata": {
                    task_id: {
                        "type": task.get("type"),
                        "description": task.get("content_description"),
                        "status": "success"
                    }
                }
            }
            
        except Exception as e:
            if attempt < max_retries - 1:
                continue
            print(f"⚠️  Failed {task_id}: {str(e)}, generating fallback SVG...")
            fallback_svg = generate_fallback_svg(task)
            return {
                "subagent_results": {task_id: fallback_svg},
                "subagent_metadata": {
                    task_id: {
                        "type": task.get("type"),
                        "description": task.get("content_description"),
                        "status": "error"
                    }
                }
            }


def generate_svg_from_context(llm, messages, task):
    prompt_loader = PromptLoader()
    
    conversation_summary = "\n".join([
        f"{type(m).__name__}: {str(m.content)[:200] if hasattr(m, 'content') else ''}"
        for m in messages[-5:]
        if hasattr(m, 'content')
    ])
    
    svg_prompt = prompt_loader.load(
        "subagent/context_svg.jinja",
        task=task,
        conversation_summary=conversation_summary if conversation_summary.strip() else None
    )
    
    structured_llm = llm.with_structured_output(SVGOutput)
    
    try:
        svg_result = structured_llm.invoke([HumanMessage(content=svg_prompt)])
        return svg_result.svg_code
    except Exception as e:
        print(f"⚠️  Structured output failed, using fallback: {str(e)}")
        return generate_fallback_svg(task)


def generate_fallback_svg(task):
    description = task.get("content_description", "Visualization")[:50]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="400" height="200" viewBox="0 0 400 200">
  <rect width="400" height="200" fill="#f0f0f0" rx="10"/>
  <text x="200" y="100" text-anchor="middle" font-family="Arial" font-size="14" fill="#666">
    {description}
  </text>
  <text x="200" y="130" text-anchor="middle" font-family="Arial" font-size="10" fill="#999">
    (Generation failed - placeholder)
  </text>
</svg>'''
