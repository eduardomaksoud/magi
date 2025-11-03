from langgraph.graph import StateGraph, END
from langgraph.types import Send
from agents.state import InfographicState
from agents.style_interpreter import create_style_interpreter_node
from agents.image_evaluator import create_svg_viability_check_node, create_final_svg_evaluation_node
from agents.orchestrator_agent import create_orchestrator_nodes, create_base_svg_node
from agents.subagent import execute_subagent_task, refine_subagent_task
from tools.gpt5_generator import create_gpt5_generation_node
from utils.config_loader import ConfigLoader


def create_infographic_workflow():
    workflow = StateGraph(InfographicState)
    
    orchestrator_nodes = create_orchestrator_nodes()
    
    workflow.add_node("style_interpreter", create_style_interpreter_node())
    workflow.add_node("create_base_svg", create_base_svg_node())
    workflow.add_node("svg_viability_check", create_svg_viability_check_node())
    workflow.add_node("orchestrator_plan", orchestrator_nodes["plan"])
    workflow.add_node("execute_subagent", execute_subagent_task)
    workflow.add_node("orchestrator_review", orchestrator_nodes["review"])
    workflow.add_node("refine_subagent", refine_subagent_task)
    workflow.add_node("create_gpt5_prompt", orchestrator_nodes["create_gpt5_prompt"])
    workflow.add_node("gpt5_generate", create_gpt5_generation_node())
    workflow.add_node("evaluate_final", create_final_svg_evaluation_node())
    workflow.add_node("quality_check", orchestrator_nodes["quality_check"])
    
    workflow.set_entry_point("style_interpreter")
    
    workflow.add_edge("style_interpreter", "create_base_svg")
    workflow.add_edge("create_base_svg", "svg_viability_check")
    
    def route_after_viability_check(state):
        viability = state.get("svg_viability_score", {})
        verdict = viability.get("overall_verdict", "ACCEPTABLE")
        
        if verdict == "REGENERATE":
            raise ValueError(f"SVG base template cannot be used: {', '.join(viability.get('critical_issues', []))}")
        elif verdict == "NEEDS_WORK":
            print(f"⚠️  SVG has issues but proceeding - verdict: {verdict}")
        
        return "orchestrator_plan"
    
    workflow.add_conditional_edges(
        "svg_viability_check",
        route_after_viability_check
    )

    def spawn_subagents(state):
        tasks = state.get("visualization_tasks", [])
        return [Send("execute_subagent", {"task": task, **state}) for task in tasks]
    
    workflow.add_conditional_edges(
        "orchestrator_plan",
        spawn_subagents
    )

    workflow.add_edge("execute_subagent", "orchestrator_review")
    
    def route_after_review(state):
        # ALWAYS go to GPT-5 prompt creation after one review
        # No refinement loops to save costs
        return "create_gpt5_prompt"
    
    workflow.add_conditional_edges(
        "orchestrator_review",
        route_after_review
    )
    workflow.add_edge("create_gpt5_prompt", "gpt5_generate")
    workflow.add_edge("gpt5_generate", END)
    
    return workflow.compile()