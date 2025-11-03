from langgraph.graph import StateGraph, END
from langgraph.types import Send
from agents.state import InfographicState
from agents.image_evaluator import (
    create_png_evaluation_node, 
    create_svg_viability_check_node,
    create_final_svg_evaluation_node
)
from agents.orchestrator_agent import create_orchestrator_nodes, create_png_to_svg_node
from agents.subagent import execute_subagent_task, refine_subagent_task
from tools.stability_generator import create_stability_node
from utils.config_loader import ConfigLoader

def create_infographic_workflow():
    workflow = StateGraph(InfographicState)
    
    orchestrator_nodes = create_orchestrator_nodes()
    
    workflow.add_node("generate_base_image", create_stability_node())
    workflow.add_node("evaluate_png", create_png_evaluation_node())
    workflow.add_node("png_to_svg", create_png_to_svg_node())
    workflow.add_node("svg_viability_check", create_svg_viability_check_node())
    workflow.add_node("orchestrator_plan", orchestrator_nodes["plan"])
    workflow.add_node("execute_subagent", execute_subagent_task)
    workflow.add_node("orchestrator_review", orchestrator_nodes["review"])
    workflow.add_node("refine_subagent", refine_subagent_task)
    workflow.add_node("orchestrator_compose", orchestrator_nodes["compose"])
    workflow.add_node("quality_check", orchestrator_nodes["quality_check"])
    workflow.add_node("evaluate_final_svg", create_final_svg_evaluation_node())
    
    workflow.set_entry_point("generate_base_image")
    
    workflow.add_edge("generate_base_image", "evaluate_png")
    workflow.add_edge("evaluate_png", "png_to_svg")
    workflow.add_edge("png_to_svg", "svg_viability_check")
    
    def route_after_viability_check(state):
        viability = state.get("svg_viability_score", {})
        verdict = viability.get("overall_verdict", "ACCEPTABLE")
        
        if verdict == "REGENERATE":
            print("❌ SVG requires regeneration - verdict: REGENERATE")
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
        config = ConfigLoader()
        max_rounds = config.get("app", "max_refinement_rounds")
        
        if state.get("needs_refinement", False) and state.get("refinement_round", 0) < max_rounds:
            feedback = state.get("refinement_feedback", {})
            state["refinement_round"] = state.get("refinement_round", 0) + 1
            return [Send("refine_subagent", {"task_id": task_id, **state}) 
                    for task_id in feedback.keys()]
        else:
            return "orchestrator_compose"
    
    workflow.add_conditional_edges(
        "orchestrator_review",
        route_after_review
    )
    
    workflow.add_edge("refine_subagent", "orchestrator_review")
    workflow.add_edge("orchestrator_compose", "evaluate_final_svg")
    workflow.add_edge("evaluate_final_svg", "quality_check")
    
    def route_after_quality_check(state):
        quality_score = state.get("quality_score", 1.0)
        final_verdict = state.get("final_quality_verdict", "ACCEPTABLE")
        
        # Check both orchestrator quality and evaluator verdict
        if quality_score < 0.7 or final_verdict == "NEEDS_REVISION":
            return "orchestrator_compose"
        else:
            return END
    
    workflow.add_conditional_edges(
        "quality_check",
        route_after_quality_check
    )
    
    return workflow.compile()