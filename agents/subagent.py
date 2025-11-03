import json
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage
from utils.prompt_loader import PromptLoader
from utils.config_loader import ConfigLoader
from langchain_core.tools import Tool
from tools.web_search import search_web_tool, search_web
from tools.csv_loader import load_csv_tool
from tools.csv_manager import list_csvs_for_task, load_csv_data
from tools.code_executor import execute_code_tool
from tools.icon_api import create_icon_tool
from tools.citation_manager import CitationManager

class SubAgent:
    def __init__(self):
        config = ConfigLoader()
        model_name = config.get("models", "subagent")
        
        self.llm = ChatAnthropic(
            model=model_name,
            anthropic_api_key=config.get_api_key(),
            max_tokens=4096,
            temperature=0.3
        )
        
        self.tools = [
            search_web_tool,
            load_csv_tool,
            execute_code_tool,
            create_icon_tool
        ]
        
        self.prompt_loader = PromptLoader()
    
    def execute_task(self, task, state):
        sources = []
        web_results = []
        csv_data = []
        
        # Always search for data if it's a data visualization task
        if task.get("type") in ["chart", "stat", "timeline"]:
            # Web search for recent data
            search_query = f"{state['query']} {task.get('content_description', '')} data statistics facts"
            web_results = search_web(search_query)
            
            citation_manager = CitationManager()
            sources = citation_manager.extract_sources(web_results)
            
            # Load relevant CSV data
            csv_summaries = list_csvs_for_task(f"{state['query']} {task.get('content_description', '')}")
            csv_data = csv_summaries
        
        # Generate the prompt with all available data
        prompt = self.prompt_loader.load(
            "subagent_execute.jinja",
            task=task,
            query=state["query"],
            web_results=web_results[:5],  # Top 5 web results
            csv_data=csv_data  # Available CSV data
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        
        svg_content = self._extract_svg(response.content)
        
        # Extract any additional sources mentioned in the SVG
        if "source:" in svg_content.lower() or "data from:" in svg_content.lower():
            # The LLM may have cited sources in the SVG itself
            pass
        
        return {
            "task_id": task["id"],
            "svg": svg_content,
            "sources": sources,
            "metadata": {
                "type": task["type"],
                "position": task.get("position", {}),
                "dimensions": task.get("dimensions", {}),
                "used_csv": [csv["filename"] for csv in csv_data] if csv_data else []
            }
        }
    
    def refine(self, task, feedback, previous_svg):
        prompt = self.prompt_loader.load(
            "subagent_refine.jinja",
            task=task,
            feedback=feedback,
            previous_svg=previous_svg
        )
        
        response = self.llm.invoke([HumanMessage(content=prompt)])
        
        svg_content = self._extract_svg(response.content)
        
        return {
            "task_id": task["id"],
            "svg": svg_content,
            "metadata": task.get("metadata", {})
        }
    
    def _extract_svg(self, content: str) -> str:
        svg_start = content.find('<svg')
        svg_end = content.rfind('</svg>') + 6
        
        if svg_start != -1 and svg_end > svg_start:
            return content[svg_start:svg_end]
        
        import re
        svg_match = re.search(r'```(?:svg|xml)?\n(.*?)\n```', content, re.DOTALL)
        if svg_match:
            svg_content = svg_match.group(1).strip()
            if svg_content.startswith('<svg'):
                return svg_content
        
        return f'<svg width="400" height="300"><text x="10" y="20">Failed to generate SVG</text></svg>'

def execute_subagent_task(state):
    task = state.get("task")
    if not task:
        return {}
    
    subagent = SubAgent()
    result = subagent.execute_task(task, state)
    
    task_id = result["task_id"]
    
    from pathlib import Path
    output_dir = Path(state.get("output_dir", "outputs/current")) / "elements"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    svg_path = output_dir / f"{task_id}.svg"
    with open(svg_path, "w") as f:
        f.write(result["svg"])
    
    return_data = {
        "subagent_results": {task_id: result["svg"]},
        "subagent_metadata": {
            task_id: {
                "type": task.get("type"),
                "description": task.get("content_description"),
                "sources": result.get("sources", []),
                "used_csv": result["metadata"].get("used_csv", [])
            }
        }
    }
    
    if result.get("sources"):
        return_data["sources"] = result["sources"]
    
    return return_data

def refine_subagent_task(state):
    task_id = state.get("task_id")
    if not task_id or not state.get("refinement_feedback") or task_id not in state["refinement_feedback"]:
        return {}
    
    subagent = SubAgent()
    task = next((t for t in state["visualization_tasks"] if t["id"] == task_id), None)
    
    if not task:
        return {}
    
    feedback = state["refinement_feedback"][task_id]
    previous_svg = state.get("subagent_results", {}).get(task_id, "")
    
    result = subagent.refine(task, feedback, previous_svg)
    
    # Only return the modified field
    return {"subagent_results": {task_id: result["svg"]}}
