from langgraph.graph import StateGraph, END
from langgraph.types import Send

from graphs.state import InfographicState
from nodes import orchestrator, subagent, synthesize, judge, collect_sources

def spawn_subagents(state):
    tasks = state.get("visualization_tasks", [])
    return [Send("execute_subagent", {"task": task, **state}) for task in tasks]

def create_infographic_workflow():
    workflow = StateGraph(InfographicState)
    
    workflow.add_node("plan", orchestrator)
    workflow.add_node("execute_subagent", subagent)
    workflow.add_node("collect_sources", collect_sources)
    workflow.add_node("synthesize", synthesize)
    workflow.add_node("judge", judge)
    
    workflow.set_entry_point("plan")
    
    workflow.add_conditional_edges(
        "plan",
        spawn_subagents
    )
    
    workflow.add_edge("execute_subagent", "collect_sources")
    workflow.add_edge("collect_sources", "synthesize")
    workflow.add_edge("synthesize", "judge")
    workflow.add_edge("judge", END)
    
    return workflow.compile()
