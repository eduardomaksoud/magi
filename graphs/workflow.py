from langgraph.graph import StateGraph, END
from langgraph.types import Send
from agents.state import InfographicState
from agents.style_interpreter import create_style_interpreter_node
from agents.orchestrator_agent import create_orchestrator_nodes, create_base_svg_node
from agents.subagent import execute_subagent_task
from agents.synthesizer import create_synthesizer_node


def create_infographic_workflow():
    workflow = StateGraph(InfographicState)
    
    orchestrator_nodes = create_orchestrator_nodes()
    
    workflow.add_node("style_interpreter", create_style_interpreter_node())
    workflow.add_node("create_base_svg", create_base_svg_node())
    workflow.add_node("orchestrator_plan", orchestrator_nodes["plan"])
    workflow.add_node("execute_subagent", execute_subagent_task)
    workflow.add_node("synthesize", create_synthesizer_node())
    
    workflow.set_entry_point("style_interpreter")
    
    workflow.add_edge("style_interpreter", "create_base_svg")
    workflow.add_edge("create_base_svg", "orchestrator_plan")

    def spawn_subagents(state):
        tasks = state.get("visualization_tasks", [])
        return [Send("execute_subagent", {"task": task, **state}) for task in tasks]
    
    workflow.add_conditional_edges(
        "orchestrator_plan",
        spawn_subagents
    )

    workflow.add_edge("execute_subagent", "synthesize")
    workflow.add_edge("synthesize", END)
    
    return workflow.compile()
