from langgraph.graph import END, StateGraph
from langgraph.types import Send

from graphs.state import InfographicState
from nodes import judge, orchestrator, subagent, synthesizer


def spawn_subagents(state):
    tasks = state.get("visualization_tasks", [])
    return [Send("execute_subagent", {"task": task, **state}) for task in tasks]


def create_infographic_workflow():
    workflow = StateGraph(InfographicState)

    workflow.add_node("plan", orchestrator.plan)
    workflow.add_node("execute_subagent", subagent.execute)
    workflow.add_node("synthesize", synthesizer.synthesize)
    workflow.add_node("evaluate_candidates", judge.evaluate)
    workflow.add_node("select_best", judge.select)

    workflow.set_entry_point("plan")

    workflow.add_conditional_edges("plan", spawn_subagents)

    workflow.add_edge("execute_subagent", "synthesize")
    workflow.add_edge("synthesize", "evaluate_candidates")
    workflow.add_edge("evaluate_candidates", "select_best")
    workflow.add_edge("select_best", END)

    return workflow.compile()
